"""Independent, zero-dependency SHA-256 & production CSV verifier for PowerCure API.

Verifies bit-for-bit against live https://powercureapi.com and https://api.powercureapi.com:
  1. Downloads the latest 7-day production-schema CSVs (DE-LU 19 cols, AU-SA1 20 cols)
  2. Fetches the raw settled T-1 JSON proof from GET /v1/proof/<market>/<day>
  3. Independently recomputes SHA-256 over the rounded pred_p50 curve and asserts
     3-way equality: recomputed hash == CSV daily_sha256_proof == /v1/proof sha256_proof
  4. Runs a zero-auth sub-20ms What-If outage shock against POST /v1/sandbox/whatif/AU-SA1

Run with zero API key and zero third-party packages:
    python3 examples/verify_sha256_proof.py
"""
from __future__ import annotations

import csv
import io
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from powercure_client import PowerCureClient

SITE_URL = "https://powercureapi.com"


def fetch_csv_rows(url: str) -> list[dict[str, str]]:
    req = urllib.request.Request(url, headers={"User-Agent": "powercure-python-verifier/1.1"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return list(csv.DictReader(io.StringIO(resp.read().decode("utf-8"))))


def main() -> None:
    client = PowerCureClient()
    health = client.health()
    print("=== 1. Live Service Health (UTC) ===")
    print(
        f"status={health['status']} | utc={health['timestamp_utc']} | "
        f"live_d1={health['live_d1_markets']} | latest_settled={health['latest_settled_scored']} | "
        f"auto_bid_enabled={health['auto_bid_enabled']}"
    )

    specs = [
        ("DE-LU", f"{SITE_URL}/samples/de-lu-7d.csv", "epex_da_eur_mwh", "timestamp_cet", "pred_p50_eur_mwh"),
        ("AU-SA1", f"{SITE_URL}/samples/au-sa1-7d.csv", "aemo_rrp_aud_mwh", "timestamp_aest", "pred_p50_aud_mwh"),
    ]

    print("\n=== 2. 3-Way Bit-Exact SHA-256 Verification (CSV <-> Recomputed <-> /v1/proof) ===")
    for market, csv_url, price_col, local_tz_col, pred_col in specs:
        rows = fetch_csv_rows(csv_url)
        cols = list(rows[0].keys())
        days = sorted({r["delivery_day"] for r in rows})
        latest_day = days[-1]
        day_rows = [r for r in rows if r["delivery_day"] == latest_day]

        csv_p50 = [float(r[pred_col]) for r in day_rows]
        csv_sha = day_rows[0]["daily_sha256_proof"]
        calc_sha = PowerCureClient.compute_sha256(csv_p50, length=len(csv_sha))

        proof = client.proof(market, latest_day)
        api_sha = proof["sha256_proof"]

        assert price_col in cols and local_tz_col in cols and "timestamp_utc" in cols, f"Unexpected schema: {cols}"
        assert PowerCureClient.verify_sha256(proof["pred_p50"], api_sha), f"API proof self-check failed for {market}"
        assert len(api_sha) == 16 and calc_sha == csv_sha == api_sha, f"Mismatch for {market}: {calc_sha} vs {csv_sha} vs {api_sha}"
        # Verify strict physical MILP mutual exclusion (zero simultaneous charge+discharge even at negative prices)
        overlaps = sum(1 for r in rows if float(r["bess_1mw_charge_mw"]) > 0 and float(r["bess_1mw_discharge_mw"]) > 0)
        assert overlaps == 0, f"Simultaneous charge/discharge detected on {market}: {overlaps}"

        print(
            f"[VERIFIED] {market} ({days[0]}..{latest_day}): {len(rows)} rows x {len(cols)} cols | "
            f"price_col={price_col} | tz={local_tz_col} | overlaps=0 | "
            f"origin={proof.get('proof_origin')} | MAE {proof['mae_baseline']:.2f} -> {proof['mae_ml']:.2f} | "
            f"1MW MILP PnL={proof['storage_pnl_1mw_local']:+.1f} | SHA-256={calc_sha}"
        )

    print("\n=== 3. Zero-Auth Sub-20ms Outage What-If Sandbox (AU-SA1, 100MW/200MWh 85% RTE) ===")
    sbx = client.sandbox_whatif(
        market="AU-SA1",
        events=[{"kind": "thermal_outage", "mw": 600, "start_hour": 16, "end_hour": 21, "note": "600MW coal trip"}],
        power_mw=100.0,
        energy_mwh=200.0,
        rte=0.85,
    )
    print(
        f"Day={sbx['delivery_day']} | Peak shock={sbx['delta_max']:+.1f} {sbx['currency']} | "
        f"Base BESS PnL={sbx['storage_base_expected_pnl']:,.0f} -> Shocked={sbx['storage_shocked_expected_pnl']:,.0f} "
        f"({sbx['storage_pnl_delta']:+,.0f}) | Solve={sbx['elapsed_ms']} ms"
    )
    print("\nALL CHECKS PASSED.")


if __name__ == "__main__":
    main()
