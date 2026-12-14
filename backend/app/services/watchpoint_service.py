from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.city import City
from app.models.location import Location
from app.models.notification import Notification
from app.models.watchpoint import Watchpoint
from app.services.air_quality_service import get_current_for_city
from app.services.hazard_service import nearby_hazards
from app.utils.geo import haversine_km, point_wkt


def create_watchpoint(db: Session, user_id: UUID, data: dict) -> Watchpoint:
    geom = point_wkt(data["longitude"], data["latitude"])
    wp = Watchpoint(user_id=user_id, geom=geom, **data)
    db.add(wp)
    db.commit()
    db.refresh(wp)
    return wp


def list_watchpoints(db: Session, user_id: UUID) -> list[dict]:
    rows = db.scalars(select(Watchpoint).where(Watchpoint.user_id == user_id)).all()
    return [_dict(w) for w in rows]


def update_watchpoint(db: Session, user_id: UUID, wp_id: UUID, data: dict) -> Watchpoint | None:
    wp = db.scalar(select(Watchpoint).where(Watchpoint.id == wp_id, Watchpoint.user_id == user_id))
    if not wp:
        return None
    for k, v in data.items():
        if v is not None and hasattr(wp, k):
            setattr(wp, k, v)
    if "latitude" in data and "longitude" in data and data["latitude"] is not None:
        wp.geom = point_wkt(wp.longitude, wp.latitude)
    db.commit()
    db.refresh(wp)
    return wp


def delete_watchpoint(db: Session, user_id: UUID, wp_id: UUID) -> bool:
    wp = db.scalar(select(Watchpoint).where(Watchpoint.id == wp_id, Watchpoint.user_id == user_id))
    if not wp:
        return False
    db.delete(wp)
    db.commit()
    return True


def evaluate_watchpoints(db: Session) -> int:
    """Generate notifications for enabled watchpoints with cooldown dedupe."""
    created = 0
    watchpoints = db.scalars(select(Watchpoint).where(Watchpoint.is_enabled.is_(True))).all()
    cooldown = datetime.now(UTC) + timedelta(hours=6)
    now = datetime.now(UTC)

    for wp in watchpoints:
        # Nearby hazards
        hazards = nearby_hazards(db, wp.latitude, wp.longitude, wp.alert_radius_m)
        for hazard in hazards[:3]:
            dedupe = f"hazard:{wp.id}:{hazard['id']}"
            if _has_active_cooldown(db, wp.user_id, dedupe, now):
                continue
            db.add(
                Notification(
                    user_id=wp.user_id,
                    title=f"Hazard near {wp.name}",
                    body=f"{hazard['title']} ({hazard['hazard_type']}) detected near your watchpoint.",
                    category="hazard",
                    dedupe_key=dedupe,
                    cooldown_until=cooldown,
                    payload={"watchpoint_id": str(wp.id), "hazard": hazard},
                )
            )
            created += 1

        # AQI threshold via nearest city that has an active monitoring location
        city_slug = _nearest_city_slug(db, wp.latitude, wp.longitude) or "lahore"
        current = get_current_for_city(db, city_slug)
        if not current:
            continue
        idx = (current.get("indices") or {}).get(wp.preferred_aqi_standard) or {}
        value = idx.get("value")
        if value is None:
            continue
        if value >= wp.aqi_threshold:
            dedupe = f"aqi:{wp.id}:{int(value)}"
            if _has_active_cooldown(db, wp.user_id, dedupe, now):
                continue
            db.add(
                Notification(
                    user_id=wp.user_id,
                    title=f"AQI alert for {wp.name}",
                    body=f"{wp.preferred_aqi_standard} AQI is {value}, above your threshold of {wp.aqi_threshold}.",
                    category="aqi",
                    dedupe_key=dedupe,
                    cooldown_until=cooldown,
                    payload={"watchpoint_id": str(wp.id), "aqi": idx},
                )
            )
            created += 1

    db.commit()
    return created


def _nearest_city_slug(db: Session, lat: float, lon: float) -> str | None:
    """Pick the closest city that has at least one active location."""
    cities = list(
        db.scalars(
            select(City)
            .join(Location, Location.city_id == City.id)
            .where(Location.is_active.is_(True))
            .distinct()
        ).all()
    )
    if not cities:
        cities = list(db.scalars(select(City)).all())
    if not cities:
        return None
    nearest = min(cities, key=lambda c: haversine_km(lat, lon, c.latitude, c.longitude))
    return nearest.slug


def _has_active_cooldown(db: Session, user_id: UUID, dedupe_key: str, now: datetime) -> bool:
    existing = db.scalar(
        select(Notification).where(
            Notification.user_id == user_id,
            Notification.dedupe_key == dedupe_key,
            Notification.cooldown_until.is_not(None),
            Notification.cooldown_until > now,
        )
    )
    return existing is not None


def _dict(wp: Watchpoint) -> dict:
    return {
        "id": str(wp.id),
        "name": wp.name,
        "latitude": wp.latitude,
        "longitude": wp.longitude,
        "alert_radius_m": wp.alert_radius_m,
        "aqi_threshold": wp.aqi_threshold,
        "preferred_aqi_standard": wp.preferred_aqi_standard,
        "is_enabled": wp.is_enabled,
    }
