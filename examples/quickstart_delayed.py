"""Run right away with ZERO API key against live https://api.powercureapi.com."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from powercure_client import PowerCureClient


def main() -> None:
    client = PowerCureClient()

    health = client.health()
    print("=== Service Health ===")
    print("Status:", health["status"], "| Live D+1 markets:", health["live_d1_markets"])
    print("auto_bid_enabled:", health["auto_bid_enabled"])

    board = client.leaderboard()["leaderboard"]
    print("\n=== Public SHA-256 Verified Benchmark ===")
    for market, stats in board.items():
        proof = stats.get("live_d1_frozen_proof") or {}
        print(
            f"{market}: MAE {stats['mae_baseline']:.2f} -> {stats['mae_weather_ml']:.2f} "
            f"({stats['mae_improvement_pct']:+.1f}%) | "
            f"100MW BESS {stats['bess_100mw_annualized_ml_local_m']:.2f}M/yr "
            f"({stats['oracle_capture_pct_ml']}% Oracle, {len(stats['losing_months_ml'])} losing months) | "
            f"Live D+1 {proof.get('delivery_day')} SHA-256={proof.get('sha256_proof')}"
        )

    fc = client.forecast("AU-SA1")
    print("\n=== Free T-1 Delayed Forecast Sample (AU-SA1) ===")
    print(
        f"Day={fc['delivery_day']} | Slots={fc['n_slots']} | SHA-256={fc['sha256_proof']} | "
        f"Predicted Spread={fc['predicted_spread']} {fc['currency'].split('/')[0]}"
    )
    print("First 6 slots p50:", fc["pred_p50"][:6])


if __name__ == "__main__":
    main()
