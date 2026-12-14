"""Provider ingest helpers — persist OpenAQ / OpenWeather into existing models."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.aqi_engine.service import calculate_all_standards
from app.integrations.openaq.client import OpenAQClient
from app.integrations.openweather.client import OpenWeatherClient
from app.models.air_quality import AirQualityData, DataQualityStatus, ReadingOrigin
from app.models.city import City
from app.models.forecast import Forecast
from app.models.location import Location, LocationKind
from app.models.provider import DataProvider
from app.utils.geo import point_wkt

logger = logging.getLogger(__name__)

_OW_POLLUTANT_MAP = {
    "pm2_5": "pm25",
    "pm10": "pm10",
    "no2": "no2",
    "so2": "so2",
    "o3": "o3",
    "co": "co",
}


def _provider(db: Session, code: str) -> DataProvider | None:
    return db.scalar(select(DataProvider).where(DataProvider.code == code))


def _featured_cities(db: Session) -> list[City]:
    rows = list(db.scalars(select(City).where(City.is_featured.is_(True)).order_by(City.name)).all())
    if rows:
        return rows
    return list(db.scalars(select(City).order_by(City.name).limit(8)).all())


def _upsert_location(
    db: Session,
    *,
    external_id: str,
    name: str,
    kind: LocationKind,
    city: City,
    provider: DataProvider | None,
    lat: float,
    lon: float,
    is_demo: bool = False,
) -> Location:
    loc = db.scalar(select(Location).where(Location.external_id == external_id))
    if loc:
        loc.name = name
        loc.latitude = lat
        loc.longitude = lon
        loc.geom = point_wkt(lon, lat)
        loc.city_id = city.id
        loc.provider_id = provider.id if provider else loc.provider_id
        loc.is_demo = is_demo
        loc.is_active = True
        return loc
    loc = Location(
        name=name,
        external_id=external_id,
        kind=kind,
        city_id=city.id,
        provider_id=provider.id if provider else None,
        latitude=lat,
        longitude=lon,
        geom=point_wkt(lon, lat),
        is_demo=is_demo,
        description=f"Ingested from {provider.code if provider else 'provider'}",
    )
    db.add(loc)
    db.flush()
    return loc


def _parse_openaq_parameter(raw: Any) -> str | None:
    if raw is None:
        return None
    if isinstance(raw, dict):
        name = raw.get("name") or raw.get("id") or raw.get("displayName")
        return str(name).lower().replace(".", "").replace("_", "") if name else None
    text = str(raw).lower().replace(".", "").replace("_", "")
    aliases = {"pm25": "pm25", "pm2_5": "pm25", "pm10": "pm10", "no2": "no2", "so2": "so2", "o3": "o3", "co": "co"}
    return aliases.get(text, text if text in {"pm25", "pm10", "no2", "so2", "o3", "co"} else None)


def _parse_datetime(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        # OpenWeather epoch seconds
        if value > 1_000_000_000_000:
            value = value / 1000
        return datetime.fromtimestamp(value, tz=UTC)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _add_reading(
    db: Session,
    *,
    location: Location,
    provider: DataProvider | None,
    pollutant: str,
    value: float,
    unit: str,
    measured_at: datetime,
    origin: ReadingOrigin,
    quality: DataQualityStatus,
    raw: dict | None = None,
    license_text: str | None = None,
) -> None:
    exists = db.scalar(
        select(AirQualityData).where(
            AirQualityData.location_id == location.id,
            AirQualityData.pollutant == pollutant,
            AirQualityData.measured_at == measured_at,
        )
    )
    if exists:
        return
    calc = calculate_all_standards(
        {pollutant: {"value": value, "unit": unit}},
        data_quality=quality.value,
    )
    db.add(
        AirQualityData(
            location_id=location.id,
            provider_id=provider.id if provider else None,
            pollutant=pollutant,
            value=value,
            unit=unit,
            averaging_period="1h",
            measured_at=measured_at,
            ingested_at=datetime.now(UTC),
            latitude=location.latitude,
            longitude=location.longitude,
            quality_status=quality,
            origin=origin,
            source_license=license_text,
            aqi_results=calc,
            raw_payload=raw,
        )
    )


async def _ingest_openaq_station(
    db: Session,
    *,
    client: OpenAQClient,
    city: City,
    provider: DataProvider | None,
    station: dict,
) -> int:
    """Upsert one OpenAQ station and store its latest readings. Returns reading count."""
    ext_id = str(station.get("id") or station.get("uuid") or f"openaq-{city.slug}")
    coords = station.get("coordinates") or {}
    lat = float(coords.get("latitude") or city.latitude)
    lon = float(coords.get("longitude") or city.longitude)
    name = station.get("name") or f"{city.name} OpenAQ station"

    loc = _upsert_location(
        db,
        external_id=f"openaq-{ext_id}",
        name=str(name)[:200],
        kind=LocationKind.STATION,
        city=city,
        provider=provider,
        lat=lat,
        lon=lon,
        is_demo=False,
    )

    sensor_by_id: dict[int, dict] = {}
    for sensor in station.get("sensors") or []:
        if isinstance(sensor, dict) and sensor.get("id") is not None:
            try:
                sensor_by_id[int(sensor["id"])] = sensor
            except (TypeError, ValueError):
                continue

    readings: list[dict] = []
    try:
        loc_id = station.get("id")
        if loc_id is not None:
            latest_rows = await client.latest_for_location(int(loc_id))
            for item in latest_rows or []:
                if isinstance(item, dict):
                    readings.append(item)
    except Exception:
        logger.exception("OpenAQ latest_for_location failed for %s station %s", city.slug, ext_id)

    inserted = 0
    for item in readings:
        if not isinstance(item, dict):
            continue
        value = item.get("value")
        if value is None:
            continue
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            continue
        # OpenAQ uses -999 as missing/sentinel
        if numeric <= -900:
            continue

        parameter = _parse_openaq_parameter(item.get("parameter"))
        unit = "ug/m3"
        sensors_id = item.get("sensorsId") or item.get("sensorId")
        if sensors_id is not None and int(sensors_id) in sensor_by_id:
            sensor = sensor_by_id[int(sensors_id)]
            if not parameter:
                parameter = _parse_openaq_parameter(sensor.get("parameter"))
            if isinstance(sensor.get("parameter"), dict) and sensor["parameter"].get("units"):
                unit = str(sensor["parameter"]["units"])
        if parameter is None:
            continue

        measured_at = item.get("datetime") or item.get("date")
        if isinstance(measured_at, dict):
            measured_at = _parse_datetime(measured_at.get("utc") or measured_at.get("local"))
        else:
            measured_at = _parse_datetime(measured_at)
        measured_at = measured_at or datetime.now(UTC)

        _add_reading(
            db,
            location=loc,
            provider=provider,
            pollutant=parameter,
            value=numeric,
            unit=unit,
            measured_at=measured_at,
            origin=ReadingOrigin.MEASURED,
            quality=DataQualityStatus.PROVISIONAL,
            raw=item,
            license_text="OpenAQ",
        )
        inserted += 1
    return inserted


async def ingest_openaq_for_city(db: Session, city: City) -> int:
    """Fetch nearby OpenAQ stations for one city."""
    client = OpenAQClient()
    if not client.enabled:
        return 0
    provider = _provider(db, "openaq")
    inserted = 0
    try:
        locations = await client.locations_near(city.latitude, city.longitude, radius_m=25000, limit=5)
    except Exception:
        logger.exception("OpenAQ locations_near failed for %s", city.slug)
        return 0
    for station in (locations or [])[:5]:
        if not isinstance(station, dict):
            continue
        inserted += await _ingest_openaq_station(
            db, client=client, city=city, provider=provider, station=station
        )
    return inserted


async def ingest_openaq_for_cities(db: Session) -> int:
    """Fetch nearby OpenAQ stations for featured cities and store latest readings."""
    inserted = 0
    for city in _featured_cities(db):
        inserted += await ingest_openaq_for_city(db, city)
    db.commit()
    return inserted


async def ingest_openweather_for_city(db: Session, city: City) -> int:
    """Fetch OpenWeather pollution + weather for one city."""
    client = OpenWeatherClient()
    if not client.enabled:
        return 0

    provider = _provider(db, "openweather")
    inserted = 0
    loc = _upsert_location(
        db,
        external_id=f"openweather-grid-{city.slug}",
        name=f"{city.name} OpenWeather grid",
        kind=LocationKind.MODELED_GRID,
        city=city,
        provider=provider,
        lat=city.latitude,
        lon=city.longitude,
        is_demo=False,
    )

    try:
        pollution = await client.air_pollution(city.latitude, city.longitude)
    except Exception:
        logger.exception("OpenWeather air_pollution failed for %s", city.slug)
        pollution = None

    if pollution and pollution.get("list"):
        entry = pollution["list"][0]
        measured_at = _parse_datetime(entry.get("dt")) or datetime.now(UTC)
        components = entry.get("components") or {}
        pollutant_payload: dict[str, dict] = {}
        for src, dest in _OW_POLLUTANT_MAP.items():
            if src not in components:
                continue
            try:
                value = float(components[src])
            except (TypeError, ValueError):
                continue
            _add_reading(
                db,
                location=loc,
                provider=provider,
                pollutant=dest,
                value=value,
                unit="ug/m3",
                measured_at=measured_at,
                origin=ReadingOrigin.MODELED,
                quality=DataQualityStatus.PROVISIONAL,
                raw={"components": components, "main": entry.get("main")},
                license_text="OpenWeather",
            )
            pollutant_payload[dest] = {"value": value, "unit": "ug/m3"}
            inserted += 1

        exists_fc = db.scalar(
            select(Forecast).where(
                Forecast.city_id == city.id,
                Forecast.provider_code == "openweather",
                Forecast.forecast_type == "air_quality",
                Forecast.forecast_at == measured_at,
                Forecast.is_observation.is_(True),
            )
        )
        if not exists_fc:
            db.add(
                Forecast(
                    city_id=city.id,
                    location_id=loc.id,
                    provider_code="openweather",
                    forecast_type="air_quality",
                    forecast_at=measured_at,
                    horizon_hours=0,
                    aqi_payload=entry.get("main"),
                    pollutants=pollutant_payload,
                    is_observation=True,
                )
            )

    try:
        weather = await client.current_weather(city.latitude, city.longitude)
    except Exception:
        logger.exception("OpenWeather current_weather failed for %s", city.slug)
        weather = None

    if weather:
        measured_at = _parse_datetime(weather.get("dt")) or datetime.now(UTC)
        main = weather.get("main") or {}
        wind = weather.get("wind") or {}
        conditions = None
        if weather.get("weather"):
            conditions = str(weather["weather"][0].get("description") or "")[:120]
        exists_w = db.scalar(
            select(Forecast).where(
                Forecast.city_id == city.id,
                Forecast.provider_code == "openweather",
                Forecast.forecast_type == "weather",
                Forecast.forecast_at == measured_at,
                Forecast.is_observation.is_(True),
            )
        )
        if not exists_w:
            db.add(
                Forecast(
                    city_id=city.id,
                    location_id=loc.id,
                    provider_code="openweather",
                    forecast_type="weather",
                    forecast_at=measured_at,
                    horizon_hours=0,
                    temperature_c=main.get("temp"),
                    humidity=main.get("humidity"),
                    wind_speed=wind.get("speed"),
                    wind_direction=wind.get("deg"),
                    pressure=main.get("pressure"),
                    conditions=conditions,
                    is_observation=True,
                )
            )
            inserted += 1

    return inserted


async def ingest_openweather_for_cities(db: Session) -> int:
    """Fetch OpenWeather pollution + weather for featured cities."""
    inserted = 0
    for city in _featured_cities(db):
        inserted += await ingest_openweather_for_city(db, city)
    db.commit()
    return inserted


def _city_has_recent_live_readings(db: Session, city: City, hours: int = 48) -> bool:
    since = datetime.now(UTC) - timedelta(hours=hours)
    loc_ids = list(
        db.scalars(
            select(Location.id).where(
                Location.city_id == city.id,
                Location.is_active.is_(True),
                Location.is_demo.is_(False),
            )
        ).all()
    )
    if not loc_ids:
        return False
    row = db.scalar(
        select(AirQualityData.id)
        .where(AirQualityData.location_id.in_(loc_ids), AirQualityData.measured_at >= since)
        .limit(1)
    )
    return row is not None


async def ensure_live_readings_for_city(db: Session, city: City) -> None:
    """On-demand ingest when a catalog city has no recent non-demo readings."""
    if _city_has_recent_live_readings(db, city):
        return
    await ingest_openweather_for_city(db, city)
    await ingest_openaq_for_city(db, city)
    db.commit()

