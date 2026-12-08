"""Zero-dependency Python client & SHA-256 verifier for PowerCure API (https://powercureapi.com).

Usage (zero API key required for health, leaderboard, /v1/proof, T-1 delayed forecasts & T-1 sandbox):
    from powercure_client import PowerCureClient
    client = PowerCureClient()
    proof = client.proof("DE-LU", "2026-12-07")
    assert PowerCureClient.verify_sha256(proof["pred_p50"], proof["sha256_proof"])
"""
from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, Iterable, List, Optional


class PowerCureClient:
    """Minimal standard-library REST client & proof verifier for PowerCure API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "https://api.powercureapi.com",
        timeout: float = 15.0,
    ) -> None:
        self.api_key = api_key or os.environ.get("POWERCURE_API_KEY")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    @staticmethod
    def compute_sha256(pred_p50: Iterable[float], length: int = 12) -> str:
        """Compute canonical PowerCure SHA-256 digest over rounded p50 price slots."""
        raw = ",".join(f"{float(x):.2f}" for x in pred_p50).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:length]

    @classmethod
    def verify_sha256(cls, pred_p50: Iterable[float], expected_digest: str) -> bool:
        """Verify that a p50 forecast vector matches its published SHA-256 proof."""
        exp = str(expected_digest).strip().lower()
        if not exp:
            return False
        return cls.compute_sha256(pred_p50, length=len(exp)) == exp

    def _request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = {
            "Accept": "application/json",
            "User-Agent": "powercure-python-client/1.1",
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
        """Check live service status, UTC clock, latest D+1 and settled T-1 dates."""
        return self._request("GET", "/v1/health")

    def leaderboard(self) -> Dict[str, Any]:
        """Fetch public SHA-256 verified walk-forward accuracy, BESS PnL & clickable proof URLs."""
        return self._request("GET", "/v1/leaderboard")

    def proof(self, market: str, delivery_day: str) -> Dict[str, Any]:
        """Fetch raw SHA-256 proof JSON (`pred_p10/p50/p90`, settled price & LP schedule for settled days)."""
        return self._request("GET", f"/v1/proof/{market.upper()}/{delivery_day}")

    def forecast(self, market: str = "AU-SA1") -> Dict[str, Any]:
        """Fetch forecast JSON for `DE-LU` or `AU-SA1` (Free=T-1 delayed; Paid=live pre-cutoff D+1)."""
        return self._request("GET", f"/v1/forecast/{market.upper()}")

    def sandbox_whatif(
        self,
        market: str,
        events: List[Dict[str, Any]],
        power_mw: float = 100.0,
        energy_mwh: float = 200.0,
        rte: float = 0.85,
        force_alert_level: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Run public zero-auth What-If outage shock & LP re-dispatch on the settled T-1 day."""
        body: Dict[str, Any] = {
            "events": events,
            "power_mw": power_mw,
            "energy_mwh": energy_mwh,
            "rte": rte,
        }
        if force_alert_level:
            body["force_alert_level"] = force_alert_level
        return self._request("POST", f"/v1/sandbox/whatif/{market.upper()}", payload=body)

    def whatif(
        self,
        market: str,
        events: List[Dict[str, Any]],
        power_mw: float = 1.0,
        energy_mwh: float = 2.0,
        rte: float = 0.85,
        force_alert_level: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Run live D+1 sub-second off-table scenario shock & LP BESS re-dispatch (Starter/Pro key)."""
        body: Dict[str, Any] = {
            "events": events,
            "power_mw": power_mw,
            "energy_mwh": energy_mwh,
            "rte": rte,
        }
        if force_alert_level:
            body["force_alert_level"] = force_alert_level
        return self._request("POST", f"/v1/whatif/{market.upper()}", payload=body)
