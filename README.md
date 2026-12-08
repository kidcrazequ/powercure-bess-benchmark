# PowerCure BESS Benchmark & Python SDK

**Verifiable, 100% causal day-ahead electricity spot price forecasts, OOD extreme-weather risk alerts, and battery energy storage (BESS) arbitrage signals for Europe (`EPEX DE-LU`) and Australia (`AEMO NEM SA1`).**

- **Live SHA-256 Verification Leaderboard**: [https://powercureapi.com](https://powercureapi.com)
- **Free 7-Day Cleaned Sample CSVs (Zero Signup)**: [DE-LU 7d CSV](https://powercureapi.com/samples/de-lu-7d.csv) · [AU-SA1 7d 30-min CSV](https://powercureapi.com/samples/au-sa1-7d.csv) · [Combined ZIP (6 KB)](https://powercureapi.com/samples/PowerCure_7d_Sample_DE_AU.zip)
- **Public REST API & LLM Index**: `https://api.powercureapi.com` · [llms.txt](https://powercureapi.com/llms.txt)
- **Async Technical Support**: `support@powercureapi.com` (zero sales calls, self-serve)

![PowerCure Live SHA-256 Verification Leaderboard](assets/leaderboard_preview.png)

---

## Why This Benchmark Exists

Most power price forecasting vendors show cherry-picked PDF backtests and evaluate models on bare MAE/RMSE without checking whether the forecast actually makes money after **85% battery round-trip efficiency (RTE)** and **cycle degradation**.

While building PowerCure on official public datasets, we hit a counterintuitive failure mode:
> **Cutting day-ahead price MAE by ~21% with a pure LightGBM Huber model initially *reduced* battery arbitrage PnL vs a simple causal seasonal baseline.**

Why? Small slot-to-slot ML prediction ripples tricked the linear-programming (LP) battery optimizer into extra partial charge/discharge cycles, bleeding RTE and degradation costs. Decoupling **daily price level** (multi-hub Open-Meteo historical NWP + causal LightGBM/Ridge) from a **stabilized intraday shape** (`0.65 ML + 0.35 causal seasonal profile`) beat baseline on **both** MAE and realized 100MW/200MWh BESS PnL with **zero losing months**.

---

## Strictly Causal Walk-Forward Results (Zero Lookahead)

Evaluated on raw, uncapped official settlements (**Fraunhofer ISE** for Germany EPEX DE-LU; **AEMO** 5-min→30-min for South Australia NEM SA1, including 135 spikes ≥ 1,000 AUD up to 20,300 AUD and 26.8% negative intervals) with archived historical NWP forecasts (no ERA5 reanalysis leakage), 100MW/200MWh BESS, 85% RTE, and realistic cycle degradation:

| Market | Eval Window | Causal Baseline MAE | Causal Weather-ML MAE | MAE Gain | 100MW BESS / yr (ML) | Hindsight Oracle Capture | Losing Months |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Germany EPEX (`DE-LU`)** | `2026-01-15..2026-11-30` (319d) | 32.09 EUR | **24.95 EUR** | **-22.3%** | **8.26M EUR** | **90.1%** | **0 / 11** |
| **Australia NEM (`AU-SA1`, 30m)** | `2026-01-15..2026-11-30` (320d) | 63.98 AUD | **51.15 AUD** | **-20.1%** | **8.32M AUD** (+660K vs base) | **44.5%** (raw uncapped) | **0 / 11** |

### Top-10 Spike Day vs. Remaining 310-Day Regime Split (100MW/200MWh, 85% RTE)

| Market | Top-10 Spike Days (ML Revenue / Share) | Remaining Days (ML Revenue / Lift vs Base) | Operational Takeaway |
| --- | --- | --- | --- |
| **Germany EPEX (`DE-LU`)** | 0.68M EUR (**8.2%** of annual ML, 90.7% Oracle) | 7.58M EUR (**91.8%** of annual ML) | Smooth structural arbitrage — NWP weather-ML captures 90.1% of oracle |
| **Australia NEM (`AU-SA1`)** | 3.82M AUD (**45.9%** of ML; Oracle = 9.29M / 49.7%) | 4.50M AUD (**+0.87M AUD/yr** vs 3.63M base, 47.8% Oracle) | Weather-ML dominates normal days; off-table spikes need millisecond `POST /v1/whatif` |

Every day at **08:30 UTC** (ahead of the EPEX DE-LU day-ahead auction cutoff), tomorrow's `D+1` forecast curves are locked with a **SHA-256 digest** and published live at [https://powercureapi.com](https://powercureapi.com) before settlement.

---

## Free 7-Day Cleaned Sample CSVs (Test in `pandas` in 5 Seconds)

Inspect exact timestamps, negative prices, and regional demand columns with zero signup before grabbing the full 1-year `$29` bundle:

```python
import pandas as pd

# Germany EPEX DE-LU (7 days, 168 hourly rows)
de = pd.read_csv("https://powercureapi.com/samples/de-lu-7d.csv")

# Australia AEMO NEM SA1 (7 days, 336 30-min rows + regional demand_mw)
au = pd.read_csv("https://powercureapi.com/samples/au-sa1-7d.csv")
```

---

## 30-Second Quickstart (Zero Signup, Zero Dependencies)

### 1. Test via `curl`
```bash
# Public SHA-256 benchmark & live pre-cutoff D+1 proofs
curl https://api.powercureapi.com/v1/leaderboard

# Free T-1 delayed forecast + p10/p50/p90 bands + 1MW/2MWh LP dispatch schedule
curl https://api.powercureapi.com/v1/forecast/AU-SA1
```

### 2. Run the Zero-Dependency Python Client
No `pip install` needed (pure Python 3 standard library):
```bash
git clone https://github.com/kidcrazequ/powercure-bess-benchmark.git
cd powercure-bess-benchmark
python3 examples/quickstart_delayed.py
```

### 3. Sub-Second Off-Table Scenario Shock (`POST /v1/whatif`, Pro Tier)
D-1 weather/price models cannot predict sudden unplanned coal unit trips or interconnector outages. Rather than pretending to auto-trade (`auto_bid_enabled` is permanently `false`), Pro subscribers can inject off-table grid events and recompute impacted prices + LP charge/discharge schedules in milliseconds:
```bash
export POWERCURE_API_KEY="YOUR_PRO_LICENSE_KEY"
python3 examples/pro_whatif_shock.py
```

---

## Self-Serve API Tiers (Cancel Anytime · 14-Day Refund Guarantee)

| Tier | Price | What You Get | Link |
| --- | ---: | --- | --- |
| **Free Benchmark** | **$0 / mo** | Live SHA-256 leaderboard + T-1 delayed JSON API (`DE-LU` & `AU-SA1`), zero signup | [Inspect Live Leaderboard](https://powercureapi.com) |
| **Starter Pack (One-Time)** | **$29 one-time** | **14-day full Pro API trial key** (live D+1 + `POST /v1/whatif`) + downloadable **1-year cleaned DE-LU & AU-SA1 CSVs & 320d audit ledgers** (no auto-renewal) | [Get $29 Starter Pack](https://www.creem.io/product/prod_67HthXFzNb3mp0tGN5YcID) |
| **Developer API** | **$149 / mo** | Pre-cutoff live `D+1` forecasts, `p10/p50/p90` bands, OOD 99% red-light alerts, 1MW/2MWh LP schedule | [Subscribe Self-Serve](https://www.creem.io/product/prod_3ccSLvj6R4iw6B1fSixF6E) |
| **Pro BESS Desk / EMS** | **$499 / mo** | Everything in Developer + sub-second `POST /v1/whatif/{market}` outage shock engine + commercial desk license | [Subscribe Self-Serve](https://www.creem.io/product/prod_4CldoWqhZNmUXEToHA5d2s) |

Need another European or NEM zone (`NSW1`, `QLD1`, `GB`, `NL`, `ERCOT`)? Open an issue in this repo or email `support@powercureapi.com`.

---

## Disclaimer & Compliance

All outputs are statistical decision-support forecasts derived strictly from official public market (Fraunhofer ISE, AEMO) and weather (Open-Meteo) datasets. `auto_bid_enabled` is permanently `false`. Not financial advice or guaranteed returns.
