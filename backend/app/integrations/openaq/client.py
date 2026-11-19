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
        params = {"coordinates": f"{lat},{lon}", "radius": radius_m, "limit": limit}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{BASE}/locations", headers=headers, params=params)
            if resp.status_code == 429:
                raise RuntimeError("OpenAQ rate limited")
            resp.raise_for_status()
            return resp.json().get("results", [])

    async def latest_for_location(self, location_id: int) -> list[dict]:
        if not self.enabled:
            return []
        headers = {"X-API-Key": self.settings.openaq_api_key}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{BASE}/locations/{location_id}/latest", headers=headers)
            resp.raise_for_status()
            return resp.json().get("results", [])
