from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.watchpoint import WatchpointCreate, WatchpointUpdate
from app.services import watchpoint_service

router = APIRouter()


@router.get("")
def list_mine(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"items": watchpoint_service.list_watchpoints(db, user.id)}


@router.post("")
def create(payload: WatchpointCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wp = watchpoint_service.create_watchpoint(db, user.id, payload.model_dump())
    return watchpoint_service._dict(wp)


@router.patch("/{watchpoint_id}")
def update(
    watchpoint_id: UUID,
    payload: WatchpointUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wp = watchpoint_service.update_watchpoint(db, user.id, watchpoint_id, payload.model_dump(exclude_unset=True))
    if not wp:
        raise HTTPException(status_code=404, detail="Watchpoint not found")
    return watchpoint_service._dict(wp)


@router.delete("/{watchpoint_id}")
def delete(watchpoint_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ok = watchpoint_service.delete_watchpoint(db, user.id, watchpoint_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Watchpoint not found")
    return {"ok": True}
