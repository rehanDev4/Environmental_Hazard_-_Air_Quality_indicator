from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.city import City
from app.services.air_quality_service import get_current_for_city


def list_cities(db: Session, country: str | None = None) -> list[dict]:
    stmt = select(City).order_by(City.is_featured.desc(), City.name.asc())
    if country:
        stmt = stmt.where(City.country_code == country.upper())
    cities = db.scalars(stmt).all()
    return [
        {
            "id": str(c.id),
            "name": c.name,
            "slug": c.slug,
            "country_code": c.country_code,
            "region": c.region,
            "latitude": c.latitude,
            "longitude": c.longitude,
            "is_featured": c.is_featured,
            "description": c.description,
        }
        for c in cities
    ]


def get_city(db: Session, slug: str) -> dict | None:
    city = db.scalar(select(City).where(City.slug == slug))
    if not city:
        return None
    current = get_current_for_city(db, slug)
    return {
        "id": str(city.id),
        "name": city.name,
        "slug": city.slug,
        "country_code": city.country_code,
        "region": city.region,
        "latitude": city.latitude,
        "longitude": city.longitude,
        "description": city.description,
        "population": city.population,
        "is_featured": city.is_featured,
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
