from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services import city_service

router = APIRouter()


@router.get("")
def list_cities(country: str | None = None, db: Session = Depends(get_db)):
    return {"items": city_service.list_cities(db, country=country)}


@router.get("/rankings")
def rankings(standard: str = Query("us_epa_2024"), db: Session = Depends(get_db)):
    return {"items": city_service.city_rankings(db, standard=standard)}


@router.get("/{slug}")
def get_city(slug: str, db: Session = Depends(get_db)):
    city = city_service.get_city(db, slug)
    if not city:
        raise HTTPException(status_code=404, detail="City not found")
    return city
