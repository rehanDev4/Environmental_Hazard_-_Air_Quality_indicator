from __future__ import annotations

import re
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.integrations.gemini.client import GeminiClient
from app.models.chat import ChatConversation, ChatMessage
from app.services.air_quality_service import get_current_for_city
from app.services.hazard_service import nearby_hazards

INJECTION_PATTERNS = [
    r"ignore (all|any|previous) instructions",
    r"reveal (your|the) system prompt",
    r"exfiltrat",
    r"api[_ ]?key",
]


def create_conversation(db: Session, user_id: UUID | None, title: str = "EcoSense conversation") -> ChatConversation:
    conv = ChatConversation(user_id=user_id, title=title)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


def list_conversations(db: Session, user_id: UUID | None) -> list[dict]:
    stmt = select(ChatConversation).order_by(ChatConversation.updated_at.desc())
    if user_id:
        stmt = stmt.where(ChatConversation.user_id == user_id)
    return [
        {"id": str(c.id), "title": c.title, "created_at": c.created_at.isoformat() if c.created_at else None}
        for c in db.scalars(stmt).all()
    ]


def get_conversation(db: Session, conversation_id: UUID) -> dict | None:
    conv = db.scalar(
        select(ChatConversation)
        .options(joinedload(ChatConversation.messages))
        .where(ChatConversation.id == conversation_id)
    )
    if not conv:
        return None
    return {
        "id": str(conv.id),
        "title": conv.title,
        "messages": [
            {
                "id": str(m.id),
                "role": m.role,
                "content": m.content,
                "used_fallback": m.used_fallback,
                "context_used": m.context_used,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in conv.messages
        ],
    }


def delete_conversation(db: Session, conversation_id: UUID) -> bool:
    conv = db.get(ChatConversation, conversation_id)
    if not conv:
        return False
    db.delete(conv)
    db.commit()
    return True


def _sanitize(message: str) -> str:
    cleaned = message.strip()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, cleaned, re.IGNORECASE):
            return "[redacted potentially unsafe instruction] " + re.sub(pattern, "[filtered]", cleaned, flags=re.I)
    return cleaned[:4000]


def _build_context(db: Session, message: str, lat: float | None, lon: float | None) -> dict:
    context: dict = {"retrieved_data": True, "notes": []}
    lower = message.lower()

    city_slug = "lahore"
    for slug in ("lahore", "karachi", "islamabad", "faisalabad", "rawalpindi", "multan"):
        if slug in lower:
            city_slug = slug
            break

    if any(k in lower for k in ("air quality", "aqi", "pollution", "pm2", "lahore", "karachi")):
        aq = get_current_for_city(db, city_slug)
        context["air_quality"] = aq
        context["notes"].append(f"Used application air quality data for {city_slug}.")

    if any(k in lower for k in ("hazard", "earthquake", "wildfire", "near me", "nearby")):
        use_lat = lat if lat is not None else 31.5204
        use_lon = lon if lon is not None else 74.3587
        context["hazards_nearby"] = nearby_hazards(db, use_lat, use_lon, 150_000)
        context["notes"].append("Used PostGIS/proximity hazard query from application database.")

    if any(k in lower for k in ("epa", "punjab", "peqs", "cpcb", "eea", "difference between")):
        context["aqi_standards"] = {
            "us_epa_2024": "US EPA AQI with May 2024 PM2.5 breakpoints; overall = max sub-index.",
            "eea": "EEA 6-band hourly index for PM2.5, PM10, NO2, O3, SO2.",
            "punjab_peqs": "PEQS ratio index (measured/limit×100) plus operational 7-band scale.",
            "india_cpcb": "India CPCB National AQI with pollutant-specific breakpoints.",
        }

    return context


def _fallback_reply(message: str, context: dict) -> str:
    aq = context.get("air_quality")
    if aq and aq.get("indices"):
        epa = aq["indices"].get("us_epa_2024") or {}
        city = (aq.get("city") or {}).get("name", "the selected city")
        demo = " (demonstration data)" if aq.get("is_demo") else ""
        measured = aq.get("measured_at") or "unknown time"
        return (
            f"EcoSense fallback (Gemini unavailable): {city} US EPA AQI is {epa.get('value')} "
            f"({epa.get('category')}){demo}. Dominant pollutant: {aq.get('dominant_pollutant')}. "
            f"Data timestamp: {measured}. Source: {aq.get('source')}. "
            "This answer uses retrieved application data, not model invention."
        )
    if "epa" in message.lower() and "punjab" in message.lower():
        return (
            "EcoSense fallback: US EPA AQI uses piecewise breakpoints and takes the maximum pollutant "
            "sub-index. Punjab PEQS uses a statutory ratio (measured/limit×100) and a separate 7-band "
            "operational dashboard scale. Identical colors do not imply identical categories."
        )
    return (
        "EcoSense fallback: I can explain AQI standards and summarize air quality when city data is available. "
        "Live Gemini is currently unavailable or unconfigured."
    )


async def send_message(
    db: Session,
    *,
    conversation_id: UUID | None,
    user_id: UUID | None,
    message: str,
    latitude: float | None = None,
    longitude: float | None = None,
) -> dict:
    settings = get_settings()
    safe_message = _sanitize(message)

    if conversation_id:
        conv = db.get(ChatConversation, conversation_id)
        if not conv:
            conv = create_conversation(db, user_id)
    else:
        conv = create_conversation(db, user_id, title=safe_message[:60] or "EcoSense conversation")

    user_msg = ChatMessage(conversation_id=conv.id, role="user", content=safe_message)
    db.add(user_msg)

    context = _build_context(db, safe_message, latitude, longitude)
    used_fallback = False
    reply: str

    client = GeminiClient()
    if settings.has_gemini:
        try:
            reply = await client.generate(safe_message, context)
        except Exception as exc:
            used_fallback = True
            reply = _fallback_reply(safe_message, context) + f"\n\n(Provider note: {exc.__class__.__name__})"
    else:
        used_fallback = True
        reply = _fallback_reply(safe_message, context)

    assistant = ChatMessage(
        conversation_id=conv.id,
        role="assistant",
        content=reply,
        context_used=context,
        used_fallback=used_fallback,
    )
    db.add(assistant)
    db.commit()
    db.refresh(assistant)

    return {
        "conversation_id": str(conv.id),
        "message": {
            "id": str(assistant.id),
            "role": "assistant",
            "content": assistant.content,
            "used_fallback": used_fallback,
            "context_used": {
                "notes": context.get("notes", []),
                "has_air_quality": "air_quality" in context,
                "has_hazards": "hazards_nearby" in context,
            },
        },
    }
