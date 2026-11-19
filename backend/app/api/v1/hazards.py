from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services import hazard_service

router = APIRouter()


@router.get("")
def list_hazards(
    hazard_type: str | None = None,
    status: str = "active",
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    return {"items": hazard_service.list_hazards(db, hazard_type=hazard_type, status=status, limit=limit)}


@router.get("/nearby")
def nearby(
    lat: float = Query(...),
    lon: float = Query(...),
    radius_m: float = Query(100000, gt=0, le=2_000_000),
    db: Session = Depends(get_db),
):
    return {"items": hazard_service.nearby_hazards(db, lat, lon, radius_m)}


@router.get("/{hazard_id}")
def get_hazard(hazard_id: UUID, db: Session = Depends(get_db)):
    item = hazard_service.get_hazard(db, hazard_id)
    if not item:
        raise HTTPException(status_code=404, detail="Hazard not found")
    return item
