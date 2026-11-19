from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.report import ReportStatus
from app.services import air_quality_service, hazard_service, report_service

router = APIRouter()


@router.get("/stations")
def stations(
    min_lon: float | None = None,
    min_lat: float | None = None,
    max_lon: float | None = None,
    max_lat: float | None = None,
    db: Session = Depends(get_db),
):
    bbox = None
    if None not in (min_lon, min_lat, max_lon, max_lat):
        bbox = (min_lon, min_lat, max_lon, max_lat)  # type: ignore[arg-type]
    return {"items": air_quality_service.list_stations(db, bbox=bbox)}


@router.get("/hazards")
def map_hazards(db: Session = Depends(get_db)):
    return {"items": hazard_service.list_hazards(db, status="active", limit=200)}


@router.get("/reports")
def map_reports(db: Session = Depends(get_db)):
    return {"items": report_service.list_reports(db, status=ReportStatus.APPROVED.value)}
