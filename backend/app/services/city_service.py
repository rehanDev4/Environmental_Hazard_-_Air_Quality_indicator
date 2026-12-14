from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.city import City
from app.services.air_quality_service import get_current_for_city


def _city_dict(c: City) -> dict:
    return {
        "id": str(c.id),
        "name": c.name,
        "slug": c.slug,
        "country_code": c.country_code,
        "region": c.region,
        "latitude": c.latitude,
        "longitude": c.longitude,
        "is_featured": c.is_featured,
        "description": c.description,
        "population": c.population,
    }


def list_cities(
    db: Session,
    country: str | None = None,
    q: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    limit = max(1, min(limit, 200))
    offset = max(0, offset)
    stmt = select(City)
    count_stmt = select(func.count()).select_from(City)
    if country:
        cc = country.upper()
        stmt = stmt.where(City.country_code == cc)
        count_stmt = count_stmt.where(City.country_code == cc)
    if q:
        term = f"%{q.strip()}%"
        filt = or_(City.name.ilike(term), City.slug.ilike(term))
        stmt = stmt.where(filt)
        count_stmt = count_stmt.where(filt)
    total = db.scalar(count_stmt) or 0
    cities = db.scalars(
        stmt.order_by(City.is_featured.desc(), City.name.asc()).offset(offset).limit(limit)
    ).all()
    return {"items": [_city_dict(c) for c in cities], "total": total}


def get_city(db: Session, slug: str) -> dict | None:
    city = db.scalar(select(City).where(City.slug == slug))
    if not city:
        return None
    current = get_current_for_city(db, slug)
    return {
        **_city_dict(city),
        "description": city.description,
        "population": city.population,
        "air_quality": current,
    }


def city_rankings(db: Session, standard: str = "us_epa_2024", limit: int = 10) -> list[dict]:
    cities = db.scalars(select(City).where(City.is_featured.is_(True))).all()
    ranked = []
    for city in cities:
        current = get_current_for_city(db, city.slug)
        if not current:
            continue
        idx = (current.get("indices") or {}).get(standard) or {}
        ranked.append(
            {
                "city": city.name,
                "slug": city.slug,
                "aqi": idx.get("value"),
                "category": idx.get("category"),
                "color": idx.get("color"),
                "is_demo": current.get("is_demo", False),
            }
        )
    ranked.sort(key=lambda r: (r["aqi"] is None, -(r["aqi"] or 0)))
    return ranked[:limit]
