from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.report import Report, ReportStatus
from app.utils.geo import point_wkt


def create_report(db: Session, user_id: UUID, data: dict, image_path: str | None = None) -> Report:
    geom = point_wkt(data["longitude"], data["latitude"])
    report = Report(user_id=user_id, geom=geom, image_path=image_path, **data)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def list_reports(db: Session, *, status: str | None = None, mine_user_id: UUID | None = None) -> list[dict]:
    stmt = select(Report).order_by(Report.created_at.desc())
    if status:
        stmt = stmt.where(Report.status == ReportStatus(status))
    if mine_user_id:
        stmt = stmt.where(Report.user_id == mine_user_id)
    return [_dict(r) for r in db.scalars(stmt).all()]


def moderate_report(db: Session, report_id: UUID, status: str, notes: str | None = None) -> Report | None:
    report = db.get(Report, report_id)
    if not report:
        return None
    report.status = ReportStatus(status)
    report.moderator_notes = notes
    db.commit()
    db.refresh(report)
    return report


def _dict(r: Report) -> dict:
    return {
        "id": str(r.id),
        "category": r.category.value,
        "title": r.title,
        "description": r.description,
        "latitude": r.latitude,
        "longitude": r.longitude,
        "image_path": r.image_path,
        "status": r.status.value,
        "created_at": r.created_at.isoformat() if r.created_at else None,
        "moderator_notes": r.moderator_notes,
    }
