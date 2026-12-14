from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user_optional
from app.models.user import User
from app.schemas.chat import ChatMessageRequest
from app.services import chat_service

router = APIRouter()


@router.post("/message")
async def post_message(
    payload: ChatMessageRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
):
    return await chat_service.send_message(
        db,
        conversation_id=payload.conversation_id,
        user_id=user.id if user else None,
        message=payload.message,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )


@router.get("/conversations")
def conversations(db: Session = Depends(get_db), user: User | None = Depends(get_current_user_optional)):
    return {"items": chat_service.list_conversations(db, user.id if user else None)}


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: UUID,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
):
    data = chat_service.get_conversation(db, conversation_id, user.id if user else None)
    if not data:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return data


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: UUID,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
):
    ok = chat_service.delete_conversation(db, conversation_id, user.id if user else None)
    if not ok:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"ok": True}
