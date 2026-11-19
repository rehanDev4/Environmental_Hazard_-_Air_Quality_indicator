from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.aqi_engine.service import calculate_all_standards
from app.core.database import get_db
from app.services import air_quality_service

router = APIRouter()


@router.get("/current")
def current(city: str = Query(..., description="City slug"), db: Session = Depends(get_db)):
    data = air_quality_service.get_current_for_city(db, city)
    if not data:
        raise HTTPException(status_code=404, detail="City not found")
    return data


@router.get("/history")
def history(
    city: str = Query(...),
    pollutant: str = Query("pm25"),
    hours: int = Query(72, ge=1, le=720),
    db: Session = Depends(get_db),
):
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
        "is_forecast": True,
        "is_demo": True,
        "horizon_hours": 24,
        "note": "Demonstration forecast placeholder until OpenWeather key is configured.",
        "points": [
            {
                "hour_offset": h,
                "pollutants": {k: {"value": v["value"] * (1 + 0.01 * (h % 5)), "unit": v["unit"]} for k, v in pollutants.items()},
            }
            for h in (3, 6, 12, 24)
        ],
    }


@router.get("/standards")
def standards():
    sample = calculate_all_standards({"pm25": {"value": 112, "unit": "ug/m3"}}, data_quality="demo")
    return {
        "standards": [
            {"id": "us_epa_2024", "name": "US EPA AQI 2024"},
            {"id": "eea", "name": "European EEA AQI"},
            {"id": "punjab_peqs", "name": "Punjab / PEQS"},
            {"id": "india_cpcb", "name": "India CPCB National AQI"},
        ],
        "sample_lahore_pm25_112": sample,
    }
