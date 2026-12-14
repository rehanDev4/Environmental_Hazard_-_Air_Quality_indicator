from __future__ import annotations

import re
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.integrations.gemini.client import GeminiClient
from app.models.chat import ChatConversation, ChatMessage
from app.models.city import City
from app.services.air_quality_service import get_current_for_city
from app.services.hazard_service import nearby_hazards
from app.services.ingest_service import ensure_live_readings_for_city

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


def _owns_or_guest(conv: ChatConversation, user_id: UUID | None) -> bool:
    """Allow access if guest thread (no owner) or caller owns the conversation."""
    if conv.user_id is None:
        return True
    return user_id is not None and conv.user_id == user_id


def get_conversation(db: Session, conversation_id: UUID, user_id: UUID | None = None) -> dict | None:
    conv = db.scalar(
        select(ChatConversation)
        .options(joinedload(ChatConversation.messages))
        .where(ChatConversation.id == conversation_id)
    )
    if not conv or not _owns_or_guest(conv, user_id):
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


def delete_conversation(db: Session, conversation_id: UUID, user_id: UUID | None = None) -> bool:
    conv = db.get(ChatConversation, conversation_id)
    if not conv or not _owns_or_guest(conv, user_id):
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


def _resolve_city(db: Session, message_lower: str) -> City | None:
    """Match the longest city name or slug mentioned in the user message."""
    rows = db.execute(select(City.slug, City.name)).all()
    best_slug: str | None = None
    best_len = 0
    for slug, name in rows:
        for token in (name.lower(), slug.lower().replace("-", " "), slug.lower()):
            if token and len(token) >= 3 and token in message_lower and len(token) > best_len:
                best_slug = slug
                best_len = len(token)
    if not best_slug:
        return None
    return db.scalar(select(City).where(City.slug == best_slug))


def _build_context(db: Session, message: str, lat: float | None, lon: float | None) -> dict:
    context: dict = {"retrieved_data": True, "notes": []}
    lower = message.lower()

    resolved = _resolve_city(db, lower)
    city_slug = resolved.slug if resolved else "lahore"
    matched_city = bool(resolved)

    aq_triggers = ("air quality", "aqi", "pollution", "pm2")
    if matched_city or any(k in lower for k in aq_triggers):
        aq = get_current_for_city(db, city_slug)
        context["air_quality"] = aq
        context["notes"].append(f"Used application air quality data for {city_slug}.")

    if any(k in lower for k in ("hazard", "earthquake", "wildfire", "near me", "nearby")):
        if lat is not None and lon is not None:
            use_lat, use_lon = lat, lon
        elif resolved is not None:
            use_lat, use_lon = resolved.latitude, resolved.longitude
        else:
            use_lat, use_lon = 31.5204, 74.3587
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
            f"{city} US EPA AQI is {epa.get('value')} ({epa.get('category')}){demo}. "
            f"Dominant pollutant: {aq.get('dominant_pollutant')}. "
            f"Measured at {measured} via {aq.get('source')}."
        )
    if "epa" in message.lower() and "punjab" in message.lower():
        return (
            "US EPA AQI uses piecewise breakpoints and the max pollutant sub-index. "
            "Punjab PEQS uses measured/limit×100 plus a separate 7-band scale — "
            "same colors do not mean the same category."
        )
    return "I can summarize air quality or AQI standards when city data is available. Live AI is currently unavailable."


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

    resolved = _resolve_city(db, safe_message.lower())
    if resolved is not None:
        await ensure_live_readings_for_city(db, resolved)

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
