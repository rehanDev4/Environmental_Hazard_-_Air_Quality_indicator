from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.user import User, UserRole
from app.schemas.report import ReportModerate
from app.services import dashboard_service, report_service

router = APIRouter()


@router.get("/statistics")
def statistics(db: Session = Depends(get_db), user: User = Depends(require_roles(UserRole.ADMIN))):
    return dashboard_service.admin_statistics(db)


@router.get("/reports")
def admin_reports(db: Session = Depends(get_db), user: User = Depends(require_roles(UserRole.MODERATOR, UserRole.ADMIN))):
    return {"items": report_service.list_reports(db)}


@router.patch("/reports/{report_id}/moderate")
def moderate(
    report_id: UUID,
    payload: ReportModerate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.MODERATOR, UserRole.ADMIN)),
):
    report = report_service.moderate_report(db, report_id, payload.status, payload.notes)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report_service._dict(report)
