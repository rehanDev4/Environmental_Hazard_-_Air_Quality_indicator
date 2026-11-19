from __future__ import annotations

import httpx


class USGSClient:
    async def recent_earthquakes(self, min_magnitude: float = 4.5) -> list[dict]:
        url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            features = resp.json().get("features", [])
        results = []
        for feature in features:
            props = feature.get("properties") or {}
            coords = (feature.get("geometry") or {}).get("coordinates") or [None, None, None]
            mag = props.get("mag")
            if mag is None or mag < min_magnitude:
                continue
            results.append(
                {
                    "source": "usgs",
                    "external_id": feature.get("id") or props.get("code"),
                    "hazard_type": "earthquake",
                    "severity": "high" if mag >= 6 else "moderate" if mag >= 5 else "low",
                    "title": props.get("title") or f"M{mag} earthquake",
                    "description": props.get("place"),
                    "longitude": coords[0],
                    "latitude": coords[1],
                    "depth_km": coords[2],
                    "magnitude": mag,
                    "event_time": props.get("time"),
                    "status": "active",
                    "properties": props,
                }
            )
        return results
