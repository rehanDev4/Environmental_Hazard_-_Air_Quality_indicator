from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user, get_current_user_optional, require_roles
from app.models.report import ReportCategory
from app.models.user import User, UserRole
from app.schemas.report import ReportModerate
from app.services import report_service
from app.utils.uploads import save_upload

router = APIRouter()


@router.get("")
def list_reports(
    status: str | None = None,
    mine: bool = False,
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    if mine:
        if not user:
            raise HTTPException(status_code=401, detail="Authentication required")
        return {"items": report_service.list_reports(db, status=status, mine_user_id=user.id)}
    # Public approved listing for guests / regular users
    if not user or user.role not in {UserRole.ADMIN, UserRole.MODERATOR}:
        status = status or "approved"
    return {"items": report_service.list_reports(db, status=status)}


@router.post("")
async def create_report(
    category: str = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    image: UploadFile | None = File(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    image_path = None
    if image is not None and image.filename:
        image_path = await save_upload(image, settings.upload_dir, settings.max_upload_mb)
    try:
        cat = ReportCategory(category)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid category") from exc
    report = report_service.create_report(
        db,
        user.id,
        {
            "category": cat,
            "title": title,
            "description": description,
            "latitude": latitude,
            "longitude": longitude,
        },
        image_path=image_path,
    )
    return report_service._dict(report)


@router.get("/{report_id}")
def get_report(report_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = report_service.list_reports(db)
    for item in items:
        if item["id"] == str(report_id):
            return item
    raise HTTPException(status_code=404, detail="Report not found")


@router.patch("/{report_id}/moderate")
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
