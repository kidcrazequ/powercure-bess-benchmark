"""Example: Sub-second off-table scenario shock & LP BESS re-dispatch (Pro $499/mo tier).

Set POWERCURE_API_KEY in your environment with your Creem Pro license key before running:
    export POWERCURE_API_KEY="YOUR_PRO_LICENSE_KEY"
    python3 examples/pro_whatif_shock.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from powercure_client import PowerCureClient


def main() -> None:
    api_key = os.environ.get("POWERCURE_API_KEY")
    if not api_key:
        print("Set POWERCURE_API_KEY first. Subscribe self-serve at https://powercureapi.com")
        sys.exit(1)

    client = PowerCureClient(api_key=api_key)
    res = client.whatif(
        market="AU-SA1",
        events=[
            {
                "kind": "thermal_outage",
                "mw": 600,
                "start_hour": 16,
                "end_hour": 21,
                "note": "Unplanned 600MW coal unit trip during evening peak",
            }
        ],
        power_mw=1.0,
        energy_mwh=2.0,
        rte=0.85,
    )
    print("Market:", res["market"], "| Max price impact:", max(res["delta_price"]), res["currency"])
    print("Shocked p50 evening slots (16:00-21:00):", res["pred_shocked"][32:42])


if __name__ == "__main__":
    main()
