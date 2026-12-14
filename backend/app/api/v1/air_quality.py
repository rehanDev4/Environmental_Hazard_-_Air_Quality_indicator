from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.aqi_engine.service import calculate_all_standards
from app.core.database import get_db
from app.models.city import City
from app.services import air_quality_service
from app.services.ingest_service import ensure_live_readings_for_city

router = APIRouter()


@router.get("/current")
async def current(city: str = Query(..., description="City slug"), db: Session = Depends(get_db)):
    row = db.scalar(select(City).where(City.slug == city))
    if not row:
        raise HTTPException(status_code=404, detail="City not found")
    await ensure_live_readings_for_city(db, row)
    data = air_quality_service.get_current_for_city(db, city)
    if not data:
        raise HTTPException(status_code=404, detail="City not found")
    return data


@router.get("/history")
async def history(
    city: str = Query(...),
    pollutant: str = Query("pm25"),
    hours: int = Query(72, ge=1, le=720),
    db: Session = Depends(get_db),
):
    row = db.scalar(select(City).where(City.slug == city))
    if not row:
        raise HTTPException(status_code=404, detail="City not found")
    await ensure_live_readings_for_city(db, row)
    data = air_quality_service.get_history(db, city, pollutant=pollutant, hours=hours)
    if not data:
        raise HTTPException(status_code=404, detail="City not found")
    return data


@router.get("/forecast")
def forecast(city: str = Query(...), db: Session = Depends(get_db)):
    current = air_quality_service.get_current_for_city(db, city)
    if not current:
        raise HTTPException(status_code=404, detail="City not found")
    # MVP: labeled demonstration forecast horizon from current pollutants
    pollutants = current.get("pollutants") or {}
    return {
        "city": current.get("city"),
        "is_demo": current.get("is_demo"),
        "source": current.get("source"),
        "horizon_hours": 24,
        "note": "Derived from latest stored concentrations; not a regulatory forecast.",
        "pollutants": pollutants,
        "indices": current.get("indices"),
    }


@router.get("/standards")
def standards():
    sample = {"pm25": {"value": 35, "unit": "ug/m3"}, "pm10": {"value": 50, "unit": "ug/m3"}}
    return calculate_all_standards(sample, data_quality="verified")
