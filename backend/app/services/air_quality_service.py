from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, joinedload

from app.aqi_engine.service import calculate_all_standards
from app.core.config import get_settings
from app.models.air_quality import AirQualityData
from app.models.city import City
from app.models.location import Location


def _latest_by_pollutant(rows: list[AirQualityData]) -> dict[str, AirQualityData]:
    latest: dict[str, AirQualityData] = {}
    for row in rows:
        current = latest.get(row.pollutant)
        if not current or row.measured_at > current.measured_at:
            latest[row.pollutant] = row
    return latest


def _preferred_location_with_latest(
    db: Session, locations: list[Location]
) -> tuple[Location | None, dict[str, AirQualityData]]:
    """Prefer non-demo stations with recent readings; widen window then fall back."""
    if not locations:
        return None, {}

    candidates = sorted(locations, key=lambda loc: (loc.is_demo, loc.kind.value != "station"))
    preferred = candidates[0]
    latest: dict[str, AirQualityData] = {}
    for window_hours in (48, 24 * 30):
        since = datetime.now(UTC) - timedelta(hours=window_hours)
        for loc in candidates:
            rows = db.scalars(
                select(AirQualityData)
                .where(AirQualityData.location_id == loc.id, AirQualityData.measured_at >= since)
                .order_by(AirQualityData.measured_at.desc())
            ).all()
            latest = _latest_by_pollutant(list(rows))
            if latest:
                preferred = loc
                break
        if latest:
            break
    return preferred, latest


def get_current_for_city(db: Session, city_slug: str) -> dict | None:
    city = db.scalar(select(City).where(City.slug == city_slug))
    if not city:
        return None

    locations = list(
        db.scalars(select(Location).where(Location.city_id == city.id, Location.is_active.is_(True))).all()
    )
    if not locations:
        return {
            "city": _city_dict(city),
            "location": None,
            "is_demo": False,
            "pollutants": {},
            "indices": {},
            "message": "No monitoring locations for this city.",
        }

    preferred, latest = _preferred_location_with_latest(db, locations)
    if not preferred:
        return {
            "city": _city_dict(city),
            "location": None,
            "is_demo": False,
            "pollutants": {},
            "indices": {},
            "message": "No monitoring locations for this city.",
        }

    pollutants = {
        p: {
            "value": r.value,
            "unit": r.unit,
            "averaging_period": r.averaging_period,
            "measured_at": r.measured_at.isoformat(),
            "origin": r.origin.value,
            "quality_status": r.quality_status.value,
        }
        for p, r in latest.items()
    }
    quality = "demo" if preferred.is_demo or any(r.quality_status.value == "demo" for r in latest.values()) else "verified"
    calc = calculate_all_standards(
        {k: {"value": v["value"], "unit": v["unit"]} for k, v in pollutants.items()},
        data_quality=quality,
    )

    measured_at = max((r.measured_at for r in latest.values()), default=None)
    return {
        "city": _city_dict(city),
        "location": {
            "id": str(preferred.id),
            "name": preferred.name,
            "kind": preferred.kind.value,
            "is_demo": preferred.is_demo,
            "latitude": preferred.latitude,
            "longitude": preferred.longitude,
        },
        "is_demo": preferred.is_demo or quality == "demo",
        "measured_at": measured_at.isoformat() if measured_at else None,
        "source": "demonstration seed" if preferred.is_demo else "provider ingest",
        **calc,
    }


def get_history(db: Session, city_slug: str, pollutant: str = "pm25", hours: int = 72) -> dict | None:
    city = db.scalar(select(City).where(City.slug == city_slug))
    if not city:
        return None
    locations = list(
        db.scalars(select(Location).where(Location.city_id == city.id, Location.is_active.is_(True))).all()
    )
    preferred, _ = _preferred_location_with_latest(db, locations)
    if not preferred:
        return {"city": _city_dict(city), "points": []}
    since = datetime.now(UTC) - timedelta(hours=hours)
    rows = db.scalars(
        select(AirQualityData)
        .where(
            AirQualityData.location_id == preferred.id,
            AirQualityData.pollutant == pollutant,
            AirQualityData.measured_at >= since,
        )
        .order_by(AirQualityData.measured_at.asc())
    ).all()
    return {
        "city": _city_dict(city),
        "pollutant": pollutant,
        "points": [
            {"t": r.measured_at.isoformat(), "value": r.value, "unit": r.unit, "is_demo": r.quality_status.value == "demo"}
            for r in rows
        ],
    }


def list_stations(db: Session, bbox: tuple[float, float, float, float] | None = None) -> list[dict]:
    stmt: Select = select(Location).options(joinedload(Location.city), joinedload(Location.provider)).where(
        Location.is_active.is_(True)
    )
    if not get_settings().demo_mode:
        stmt = stmt.where(Location.is_demo.is_(False))
    locations = db.scalars(stmt).unique().all()
    results = []
    for loc in locations:
        if bbox:
            min_lon, min_lat, max_lon, max_lat = bbox
            if not (min_lon <= loc.longitude <= max_lon and min_lat <= loc.latitude <= max_lat):
                continue
        current = get_current_for_location(db, loc.id)
        results.append(
            {
                "id": str(loc.id),
                "name": loc.name,
                "kind": loc.kind.value,
                "is_demo": loc.is_demo,
                "latitude": loc.latitude,
                "longitude": loc.longitude,
                "city": loc.city.name if loc.city else None,
                "provider": loc.provider.name if loc.provider else None,
                "aqi": current,
            }
        )
    return results


def get_current_for_location(db: Session, location_id: UUID) -> dict | None:
    loc = db.get(Location, location_id)
    if not loc:
        return None
    since = datetime.now(UTC) - timedelta(hours=48)
    rows = db.scalars(
        select(AirQualityData)
        .where(AirQualityData.location_id == loc.id, AirQualityData.measured_at >= since)
        .order_by(AirQualityData.measured_at.desc())
    ).all()
    latest = _latest_by_pollutant(list(rows))
    pollutants = {p: {"value": r.value, "unit": r.unit} for p, r in latest.items()}
    quality = "demo" if loc.is_demo else "provisional"
    return calculate_all_standards(pollutants, data_quality=quality)


def _city_dict(city: City) -> dict:
    return {
        "id": str(city.id),
        "name": city.name,
        "slug": city.slug,
        "country_code": city.country_code,
        "region": city.region,
        "latitude": city.latitude,
        "longitude": city.longitude,
        "is_featured": city.is_featured,
    }
