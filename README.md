# PowerCure BESS Benchmark, Negative-Price HiGHS MILP Optimizer & Python SDK

**Open-source MIT benchmark, exact HiGHS MILP battery arbitrage solver (`charge * discharge == 0` under negative prices), causal day-ahead electricity spot price forecasts (`EPEX SPOT DE-LU` & `AEMO NEM SA1`), Open-Meteo NWP alignment, LightGBM quantile intervals (`p10/p50/p90`), and tamper-proof SHA-256 pre-cutoff verifier.**

- **Live SHA-256 Verification Leaderboard & 15ms Sandbox**: [https://powercureapi.com](https://powercureapi.com)
- **REST API Reference & OpenAPI 3.1 Spec**: [https://powercureapi.com/docs](https://powercureapi.com/docs) · [openapi.json](https://powercureapi.com/openapi.json)
- **Free 7-Day Production-Schema CSVs (Zero Signup)**: [DE-LU 7d CSV (168 rows × 19 cols)](https://powercureapi.com/samples/de-lu-7d.csv) · [AU-SA1 7d CSV (336 rows × 20 cols)](https://powercureapi.com/samples/au-sa1-7d.csv) · [Combined ZIP + Verifier README (22 KB)](https://powercureapi.com/samples/PowerCure_7d_Sample_DE_AU.zip)
- **Clickable T-1 Proof JSON & Daily GitHub Notary**: [GET /v1/proof/DE-LU/2026-12-09](https://api.powercureapi.com/v1/proof/DE-LU/2026-12-09) · [GET /v1/proof/AU-SA1/2026-12-09](https://api.powercureapi.com/v1/proof/AU-SA1/2026-12-09) · [Daily 08:35 UTC GitHub Notary Ledger](proofs/live_pre_cutoff_ledger.jsonl)
- **Standalone Negative-Price BESS MILP Fix (NumPy + SciPy HiGHS)**: [`examples/bess_milp_negative_price_fix.py`](examples/bess_milp_negative_price_fix.py)
- **Machine-Readable LLM Index & Async Support**: [llms.txt](https://powercureapi.com/llms.txt) · `support@powercureapi.com` (zero sales calls, self-serve)

![PowerCure Live SHA-256 Verification Leaderboard & Outage What-If Sandbox](assets/leaderboard_preview.png)

---

## Why This Benchmark Exists

Most power price forecasting vendors show cherry-picked PDF backtests and evaluate models on bare MAE/RMSE without checking whether the forecast actually makes money after **85% battery round-trip efficiency (RTE)** and **cycle degradation**.

While building PowerCure on official public datasets, we hit a counterintuitive failure mode:
> **Cutting day-ahead price MAE by ~21% with a pure LightGBM Huber model initially *reduced* battery arbitrage PnL vs a simple causal seasonal baseline.**

Why? Small slot-to-slot ML prediction ripples tricked the linear-programming (LP) battery optimizer into extra partial charge/discharge cycles, bleeding RTE and degradation costs. Decoupling **daily price level** (multi-hub Open-Meteo historical NWP + causal LightGBM/Ridge) from a **stabilized intraday shape** (`0.65 ML + 0.35 causal seasonal profile`) beat baseline on **both** MAE and realized 100MW/200MWh BESS PnL with **zero losing months**.

---

## Native Market Conventions & Production CSV Schema (Zero Cross-Market Mixing)

All API timestamps are UTC ISO-8601 (`Z`), and all prices/PnL fields use native market currency (`EUR/MWh` for DE-LU, `AUD/MWh` for AU-SA1) with zero synthetic cross-market columns:

| Market | Official Exchange & Clearing Mechanism | Resolution | Local Timezone | Free 7-Day Sample Columns (`2026-12-01..T-1`) |
| --- | --- | --- | --- | --- |
| **`DE-LU`** | EPEX SPOT Day-Ahead Auction (via Fraunhofer ISE Energy-Charts) | 24 × 1h | `Europe/Berlin` (CET/CEST) | **19 cols**: `timestamp_utc`, `timestamp_cet`, `epex_da_eur_mwh`, Hamburg/Munich hourly Open-Meteo NWP, causal LightGBM Quantile Regression `pred_p10/p90` (`alpha=0.10/0.90`), `ood_alert_level`, exact HiGHS MILP `charge/discharge/soc/slot_pnl` (`charge*discharge == 0`), 16-hex `daily_sha256_proof` |
| **`AU-SA1`** | AEMO NEM South Australia 30-min Regional Reference Price (no DA auction) | 48 × 30m | `AEST (UTC+10:00)` year-round | **20 cols**: `timestamp_utc`, `timestamp_aest`, `aemo_rrp_aud_mwh`, `total_demand_mw`, Adelaide/Hornsdale hourly Open-Meteo NWP **forward-filled cleanly to 30m**, causal LightGBM Quantile Regression `pred_p10/p90`, `ood_alert_level`, exact HiGHS MILP `charge/discharge/soc/slot_pnl` (`charge*discharge == 0` even at `-323 AUD/MWh`), 16-hex `daily_sha256_proof` |

---

## Strictly Causal Walk-Forward Results (Zero Lookahead)

- **Raw 1-Year Official Clearing Archive**: `2025-12-01` to `2026-11-30` (initial 45 days reserved strictly for causal expanding-window model warm-up).
- **Locked Walk-Forward Benchmark**: `2026-01-15` to `2026-11-30` (`319` days DE-LU, `320` days AU-SA1), plus **daily live T-1 scoring** continuing from `2026-12-01` onward.
- Evaluated on raw, uncapped official settlements (including 135 AU-SA1 spikes ≥ 1,000 AUD up to 20,300 AUD and 26.8% negative intervals) with archived historical NWP forecasts (no ERA5 reanalysis leakage), 100MW/200MWh BESS, 85% RTE, and realistic cycle degradation:

| Market | Walk-Forward Window | Causal Baseline MAE | Causal Weather-ML MAE | MAE Gain | 100MW MILP / yr (ML) | Hindsight MILP Oracle Capture | Losing Months |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Australia NEM (`AU-SA1`, 30m)** | `2026-01-15..2026-11-30` (320d) | 63.98 AUD | **51.15 AUD** | **-20.1%** | **8.31M AUD** (**+641.7K / +8.37%** vs 7.67M base) | **44.5%** (of 18.68M uncapped) | **0 / 11** (base: 1/11) |
| **Germany EPEX (`DE-LU`, 1h)** | `2026-01-15..2026-11-30` (319d) | 32.09 EUR | **24.95 EUR** | **-22.2%** | **8.26M EUR** (+4.0K / +0.049% vs 8.255M base) | **90.4%** (of 9.14M) | **0 / 11** (loss days 7→4) |
| **Live Rolling T-1 (`DE-LU` / `AU-SA1`)** | `2026-12-01..2026-12-09` (9d) | — | **22.20 EUR** / **43.15 AUD** | Live T-1 | **0 simultaneous charge/discharge slots** | Clickable `/v1/proof` + GitHub Notary | Ongoing |

- **Exact Physics Enforcement (Negative-Price MILP Fix)**: Naive continuous LP solvers exploit deep negative spot prices (e.g., `-323.42 AUD/MWh` in AEMO SA1) by charging and discharging simultaneously to burn round-trip efficiency losses for artificial profit. All PowerCure schedules use exact **SciPy HiGHS MILP with binary charge/discharge mutual exclusion** (`charge_mw[t] * discharge_mw[t] == 0` in every slot) — see standalone runnable reference [`examples/bess_milp_negative_price_fix.py`](examples/bess_milp_negative_price_fix.py) (~9 ms per day).
- **Heteroscedastic Quantile Intervals**: `pred_p10` and `pred_p90` are generated via strictly causal **LightGBM Quantile Regression (`alpha=0.10 / 0.90`)** with OOD defensive widening — asymmetric and varying by hour/volatility regime rather than constant symmetric offsets.
- **Third-Party Immutable Timestamping**: Every day at **08:35 UTC** (~2.5 hours before EPEX 12:00 CET gate closure), our public [GitHub Actions Notary Workflow](.github/workflows/notarize_daily_proof.yml) automatically fetches live D+1 16-hex SHA-256 hashes and commits them to [`proofs/live_pre_cutoff_ledger.jsonl`](proofs/live_pre_cutoff_ledger.jsonl) — giving a third-party GitHub commit timestamp that cannot be backdated. Settled records explicitly distinguish `proof_origin: "live_pre_cutoff_frozen"` (with exact `frozen_at_utc`) vs `proof_origin: "causal_walkforward_backtest"`.

---

## 30-Second Independent Verification (Zero Signup, Zero Dependencies)

### 1. Run the 3-Way SHA-256 & Sample CSV Verifier (Pure Python 3 Stdlib)
Downloads live 7-day DE-LU & AU-SA1 CSVs, fetches live `/v1/proof/<market>/<day>` JSON, independently verifies `SHA-256(pred_p50)` bit-for-bit, and runs a zero-auth 15ms outage shock on the T-1 sandbox:

```bash
git clone https://github.com/kidcrazequ/powercure-bess-benchmark.git
cd powercure-bess-benchmark
python3 examples/verify_sha256_proof.py
```

### 2. Inspect in `pandas` (5 Lines)
```python
import hashlib, pandas as pd

df_de = pd.read_csv("https://powercureapi.com/samples/de-lu-7d.csv")   # 168 rows x 19 cols
df_au = pd.read_csv("https://powercureapi.com/samples/au-sa1-7d.csv")  # 336 rows x 20 cols

d = df_de[df_de["delivery_day"] == df_de["delivery_day"].max()]
raw = ",".join(f"{x:.2f}" for x in d["pred_p50_eur_mwh"]).encode()
assert hashlib.sha256(raw).hexdigest()[:16] == d["daily_sha256_proof"].iloc[0]
```

### 3. Inspect via `curl`, `quickstart_delayed.py` & Negative-Price MILP Reference
```bash
# Run standalone 9ms HiGHS MILP negative-price mutual-exclusion fix (-323 AUD/MWh test)
python3 examples/bess_milp_negative_price_fix.py

# Public clickable proof record (pred_p10/p50/p90 + actual clearing + canonical SHA-256 spec)
curl https://api.powercureapi.com/v1/proof/DE-LU/2026-12-09

# Free T-1 delayed forecast + 1MW/2MWh MILP dispatch schedule
curl https://api.powercureapi.com/v1/forecast/AU-SA1

# Run full zero-auth Python client quickstart
python3 examples/quickstart_delayed.py
```

### 4. Live D+1 Off-Table Outage Shock (`POST /v1/whatif`, Starter / Pro Key)
D-1 weather/price models cannot predict sudden unplanned coal unit trips or interconnector outages. Rather than pretending to auto-trade (`auto_bid_enabled` is permanently `false`), Starter and Pro keys can inject off-table grid events and recompute impacted prices + LP charge/discharge schedules in milliseconds:
```bash
export POWERCURE_API_KEY="YOUR_PRO_OR_STARTER_KEY"
python3 examples/pro_whatif_shock.py
```

---

## Self-Serve Tiers (Creem.io Merchant of Record · 14-Day Full Refund Guarantee)

Every paid plan — **including the one-time `$29` Starter Pack** — is backed by an unconditional **14-calendar-day full refund guarantee** ([Refund Policy](https://powercureapi.com/refund)) with instant Creem.io VAT/GST invoicing and automated 5-second API key delivery:

| Tier | Price | What You Get | Link |
| --- | ---: | --- | --- |
| **Free Benchmark** | **$0 / mo** | Live SHA-256 leaderboard, clickable `/v1/proof` ledger, T-1 delayed JSON & 7-day 19/20-col sample CSVs | [Inspect Live Leaderboard](https://powercureapi.com) |
| **Starter Pack (One-Time)** | **$29 one-time** | **14-day full Pro API trial key** (live D+1 + `POST /v1/whatif`) + instant ZIP of **1-year cleaned NWP+Price DE-LU & AU-SA1 CSVs & 319d/320d audit ledgers** (no auto-renewal, 14-day refund) | [Get $29 Starter Pack](https://www.creem.io/product/prod_67HthXFzNb3mp0tGN5YcID) |
| **Developer API** | **$149 / mo** | Pre-cutoff live `D+1` forecasts, `p10/p50/p90` bands, OOD 99% red-light alerts, 1MW/2MWh LP schedule | [Subscribe Self-Serve](https://www.creem.io/product/prod_3ccSLvj6R4iw6B1fSixF6E) |
| **Pro BESS Desk / EMS** | **$499 / mo** | Everything in Developer + live `POST /v1/whatif/{market}` outage shock engine + commercial desk license | [Subscribe Self-Serve](https://www.creem.io/product/prod_4CldoWqhZNmUXEToHA5d2s) |

Need another European or NEM zone (`NSW1`, `QLD1`, `GB`, `NL`, `ES`)? Open an issue in this repo or email `support@powercureapi.com`.

---

## Disclaimer & Compliance

All outputs are statistical decision-support forecasts derived strictly from official public market (Fraunhofer ISE, AEMO) and weather (Open-Meteo) datasets. `auto_bid_enabled` is permanently `false`. Not financial advice or guaranteed returns.
