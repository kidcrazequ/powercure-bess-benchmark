"""Zero-dependency Python client for PowerCure API (https://powercureapi.com).

Usage (no API key required for health, leaderboard, and T-1 delayed forecasts):
    from powercure_client import PowerCureClient
    client = PowerCureClient()
    print(client.leaderboard())
    print(client.forecast("AU-SA1"))
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional


class PowerCureClient:
    """Minimal standard-library REST client for PowerCure API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "https://api.powercureapi.com",
        timeout: float = 15.0,
    ) -> None:
        self.api_key = api_key or os.environ.get("POWERCURE_API_KEY")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = {
            "Accept": "application/json",
            "User-Agent": "powercure-python-client/1.0",
        }
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"PowerCure API HTTP {exc.code} on {method} {path}: {detail}") from exc

    def health(self) -> Dict[str, Any]:
        """Check live service status and loaded D+1 markets."""
        return self._request("GET", "/v1/health")

    def leaderboard(self) -> Dict[str, Any]:
        """Fetch public SHA-256 verified walk-forward accuracy and BESS arbitrage stats."""
        return self._request("GET", "/v1/leaderboard")

    def forecast(self, market: str = "AU-SA1") -> Dict[str, Any]:
        """Fetch forecast JSON for `DE-LU` or `AU-SA1` (Free=T-1 delayed; Paid=live pre-cutoff D+1)."""
        return self._request("GET", f"/v1/forecast/{market.upper()}")

    def whatif(
        self,
        market: str,
        events: List[Dict[str, Any]],
        power_mw: float = 1.0,
        energy_mwh: float = 2.0,
        rte: float = 0.85,
        force_alert_level: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Run sub-second off-table scenario shock & LP BESS re-dispatch (Pro $499/mo tier)."""
        body: Dict[str, Any] = {
            "events": events,
            "power_mw": power_mw,
            "energy_mwh": energy_mwh,
            "rte": rte,
        }
        if force_alert_level:
            body["force_alert_level"] = force_alert_level
        return self._request("POST", f"/v1/whatif/{market.upper()}", payload=body)
