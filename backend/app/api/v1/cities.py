from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.city import City
from app.services import city_service
from app.services.ingest_service import ensure_live_readings_for_city

router = APIRouter()


@router.get("")
def list_cities(
    country: str | None = None,
    q: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    return city_service.list_cities(db, country=country, q=q, limit=limit, offset=offset)


@router.get("/rankings")
def rankings(standard: str = Query("us_epa_2024"), db: Session = Depends(get_db)):
    return {"items": city_service.city_rankings(db, standard=standard)}


@router.get("/{slug}")
async def get_city(slug: str, db: Session = Depends(get_db)):
    city = db.scalar(select(City).where(City.slug == slug))
    if not city:
        raise HTTPException(status_code=404, detail="City not found")
    await ensure_live_readings_for_city(db, city)
    data = city_service.get_city(db, slug)
    if not data:
        raise HTTPException(status_code=404, detail="City not found")
    return data
