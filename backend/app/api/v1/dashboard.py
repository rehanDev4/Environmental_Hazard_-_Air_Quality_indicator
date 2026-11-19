from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services import dashboard_service

router = APIRouter()


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    return dashboard_service.dashboard_summary(db)
