from __future__ import annotations

import httpx

from app.core.config import get_settings


class OpenWeatherClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def enabled(self) -> bool:
        return self.settings.has_openweather

    async def air_pollution(self, lat: float, lon: float) -> dict | None:
        if not self.enabled:
            return None
        params = {"lat": lat, "lon": lon, "appid": self.settings.openweather_api_key}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get("https://api.openweathermap.org/data/2.5/air_pollution", params=params)
            resp.raise_for_status()
            return resp.json()

    async def air_pollution_forecast(self, lat: float, lon: float) -> dict | None:
        if not self.enabled:
            return None
        params = {"lat": lat, "lon": lon, "appid": self.settings.openweather_api_key}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                "https://api.openweathermap.org/data/2.5/air_pollution/forecast", params=params
            )
            resp.raise_for_status()
            return resp.json()

    async def current_weather(self, lat: float, lon: float) -> dict | None:
        if not self.enabled:
            return None
        params = {"lat": lat, "lon": lon, "appid": self.settings.openweather_api_key, "units": "metric"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get("https://api.openweathermap.org/data/2.5/weather", params=params)
            resp.raise_for_status()
            return resp.json()
