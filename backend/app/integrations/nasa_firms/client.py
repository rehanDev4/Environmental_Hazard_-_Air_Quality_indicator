from __future__ import annotations

import httpx

from app.core.config import get_settings


class FIRMSClient:
    """NASA FIRMS active fire CSV endpoint (requires MAP_KEY)."""

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def enabled(self) -> bool:
        return self.settings.has_firms

    async def active_fires_world_24h(self) -> list[dict]:
        if not self.enabled:
            return []
        # VIIRS SNPP 24h world CSV
        url = (
            f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/"
            f"{self.settings.nasa_firms_map_key}/VIIRS_SNPP_NRT/world/1"
        )
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            text = resp.text.strip()
        lines = text.splitlines()
        if len(lines) <= 1:
            return []
        headers = [h.strip() for h in lines[0].split(",")]
        results = []
        for line in lines[1:2000]:  # worldwide sample cap
            cols = [c.strip() for c in line.split(",")]
            row = dict(zip(headers, cols, strict=False))
            try:
                lat = float(row.get("latitude") or row.get(" Lat") or 0)
                lon = float(row.get("longitude") or row.get("Lon") or 0)
            except ValueError:
                continue
            external_id = f"{lat:.3f}_{lon:.3f}_{row.get('acq_date')}_{row.get('acq_time')}"
            results.append(
                {
                    "source": "nasa_firms",
                    "external_id": external_id,
                    "hazard_type": "thermal",
                    "severity": "moderate",
                    "title": "Active fire / thermal anomaly",
                    "description": f"FRP={row.get('frp')}, confidence={row.get('confidence')}",
                    "latitude": lat,
                    "longitude": lon,
                    "event_time": f"{row.get('acq_date')}T{row.get('acq_time', '0000')[:2]}:{row.get('acq_time', '0000')[2:]}:00Z"
                    if row.get("acq_date")
                    else None,
                    "status": "active",
                    "properties": row,
                }
            )
        return results
