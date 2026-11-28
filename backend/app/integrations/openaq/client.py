from __future__ import annotations

import httpx

from app.core.config import get_settings

BASE = "https://api.openaq.org/v3"


class OpenAQClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def enabled(self) -> bool:
        return self.settings.has_openaq

    async def locations_near(self, lat: float, lon: float, radius_m: int = 25000, limit: int = 20) -> list[dict]:
        if not self.enabled:
            return []
        headers = {"X-API-Key": self.settings.openaq_api_key}
        # OpenAQ v3: coordinates are "lat,lon"; radius max is typically 25000m
        radius = min(int(radius_m), 25000)
        params = {
            "coordinates": f"{lat},{lon}",
            "radius": radius,
            "limit": limit,
            "monitor_type": "monitor",
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{BASE}/locations", headers=headers, params=params)
            if resp.status_code == 429:
                raise RuntimeError("OpenAQ rate limited")
            if resp.status_code >= 400:
                # Retry without monitor_type for older/newer schema differences
                params.pop("monitor_type", None)
                resp = await client.get(f"{BASE}/locations", headers=headers, params=params)
            if resp.status_code >= 400:
                raise RuntimeError(f"OpenAQ locations error {resp.status_code}: {resp.text[:300]}")
            return resp.json().get("results", [])

    async def latest_for_location(self, location_id: int) -> list[dict]:
        if not self.enabled:
            return []
        headers = {"X-API-Key": self.settings.openaq_api_key}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{BASE}/locations/{location_id}/latest", headers=headers)
            resp.raise_for_status()
            return resp.json().get("results", [])
