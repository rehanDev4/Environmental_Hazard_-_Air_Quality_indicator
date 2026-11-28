from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.hazard import EnvironmentalHazard, HazardStatus
from app.utils.geo import point_wkt


def _coerce_payload(payload: dict) -> dict:
    from app.models.hazard import HazardSeverity, HazardStatus, HazardType

    data = dict(payload)
    if isinstance(data.get("hazard_type"), str):
        data["hazard_type"] = HazardType(data["hazard_type"])
    if isinstance(data.get("severity"), str):
        data["severity"] = HazardSeverity(data["severity"])
    if isinstance(data.get("status"), str):
        data["status"] = HazardStatus(data["status"])
    return data


def upsert_hazard(db: Session, payload: dict) -> EnvironmentalHazard:
    payload = _coerce_payload(payload)
    existing = db.scalar(
        select(EnvironmentalHazard).where(
            EnvironmentalHazard.source == payload["source"],
            EnvironmentalHazard.external_id == payload["external_id"],
        )
    )
    lat = payload.get("latitude")
    lon = payload.get("longitude")
    geom = point_wkt(lon, lat) if lat is not None and lon is not None else None

    if existing:
        for key, value in payload.items():
            if hasattr(existing, key) and key not in {"source", "external_id"}:
                setattr(existing, key, value)
        if geom is not None:
            existing.geom = geom
        existing.last_source_update = datetime.now(UTC)
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing

    hazard = EnvironmentalHazard(**payload, geom=geom, last_source_update=datetime.now(UTC))
    db.add(hazard)
    db.commit()
    db.refresh(hazard)
    return hazard


def list_hazards(
    db: Session,
    *,
    hazard_type: str | None = None,
    status: str = "active",
    limit: int = 100,
) -> list[dict]:
    stmt = select(EnvironmentalHazard).order_by(EnvironmentalHazard.event_time.desc().nullslast()).limit(limit)
    if status:
        stmt = stmt.where(EnvironmentalHazard.status == HazardStatus(status))
    if hazard_type:
        stmt = stmt.where(EnvironmentalHazard.hazard_type == hazard_type)
    rows = db.scalars(stmt).all()
    return [_to_dict(h) for h in rows]


def get_hazard(db: Session, hazard_id) -> dict | None:
    h = db.get(EnvironmentalHazard, hazard_id)
    return _to_dict(h) if h else None


def nearby_hazards(db: Session, lat: float, lon: float, radius_m: float = 100_000) -> list[dict]:
    sql = text(
        """
        SELECT id FROM environmental_hazards
        WHERE status = 'active'
          AND geom IS NOT NULL
          AND ST_DWithin(
            geom::geography,
            ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
            :radius
          )
        ORDER BY ST_Distance(
            geom::geography,
            ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
        )
        LIMIT 50
        """
    )
    try:
        ids = db.execute(sql, {"lat": lat, "lon": lon, "radius": radius_m}).scalars().all()
        rows = [db.get(EnvironmentalHazard, i) for i in ids]
        return [_to_dict(h) for h in rows if h]
    except Exception:
        # Fallback without PostGIS operators (demo / non-spatial)
        rows = db.scalars(
            select(EnvironmentalHazard).where(EnvironmentalHazard.status == HazardStatus.ACTIVE).limit(50)
        ).all()
        scored = []
        for h in rows:
            if h.latitude is None or h.longitude is None:
                continue
            dist = ((h.latitude - lat) ** 2 + (h.longitude - lon) ** 2) ** 0.5 * 111_000
            if dist <= radius_m:
                scored.append((_to_dict(h), dist))
        scored.sort(key=lambda x: x[1])
        return [s[0] for s in scored]


def mark_stale(db: Session, older_than_hours: int = 72) -> int:
    cutoff = datetime.now(UTC) - timedelta(hours=older_than_hours)
    rows = db.scalars(
        select(EnvironmentalHazard).where(
            EnvironmentalHazard.status == HazardStatus.ACTIVE,
            EnvironmentalHazard.last_source_update < cutoff,
        )
    ).all()
    for row in rows:
        row.status = HazardStatus.STALE
    db.commit()
    return len(rows)


def _to_dict(h: EnvironmentalHazard) -> dict:
    return {
        "id": str(h.id),
        "source": h.source,
        "external_id": h.external_id,
        "hazard_type": h.hazard_type.value,
        "severity": h.severity.value,
        "title": h.title,
        "description": h.description,
        "latitude": h.latitude,
        "longitude": h.longitude,
        "event_time": h.event_time.isoformat() if h.event_time else None,
        "status": h.status.value,
        "magnitude": h.magnitude,
        "depth_km": h.depth_km,
        "properties": h.properties,
        "last_source_update": h.last_source_update.isoformat() if h.last_source_update else None,
    }
