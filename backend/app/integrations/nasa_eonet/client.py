from __future__ import annotations

import httpx


class EONETClient:
    async def events(self, limit: int = 200) -> list[dict]:
        url = "https://eonet.gsfc.nasa.gov/api/v3/events"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url, params={"status": "open", "limit": limit})
            resp.raise_for_status()
            events = resp.json().get("events", [])

        mapped = []
        for event in events:
            cats = event.get("categories") or []
            cat_title = (cats[0].get("title") if cats else "other").lower()
            hazard_type = "other"
            if "wildfire" in cat_title or "fire" in cat_title:
                hazard_type = "wildfire"
            elif "flood" in cat_title:
                hazard_type = "flood"
            elif "storm" in cat_title:
                hazard_type = "storm"
            elif "volcano" in cat_title:
                hazard_type = "volcano"
            elif "dust" in cat_title:
                hazard_type = "dust"

            geometries = event.get("geometry") or []
            lat = lon = None
            event_time = None
            if geometries:
                g0 = geometries[-1]
                coords = g0.get("coordinates")
                event_time = g0.get("date")
                if isinstance(coords, list) and len(coords) >= 2 and not isinstance(coords[0], list):
                    lon, lat = coords[0], coords[1]

            mapped.append(
                {
                    "source": "nasa_eonet",
                    "external_id": event.get("id"),
                    "hazard_type": hazard_type,
                    "severity": "moderate",
                    "title": event.get("title") or "EONET event",
                    "description": (event.get("sources") or [{}])[0].get("url"),
                    "latitude": lat,
                    "longitude": lon,
                    "event_time": event_time,
                    "status": "active",
                    "properties": event,
                }
            )
        return mapped
