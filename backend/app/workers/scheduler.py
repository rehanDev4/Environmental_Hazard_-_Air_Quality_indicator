from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.integrations.nasa_eonet.client import EONETClient
from app.integrations.nasa_firms.client import FIRMSClient
from app.integrations.usgs.client import USGSClient
from app.models.provider import DataProvider
from app.services.hazard_service import mark_stale, upsert_hazard
from app.services.ingest_service import ingest_openaq_for_cities, ingest_openweather_for_cities
from app.services.watchpoint_service import evaluate_watchpoints

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()


def _set_provider_status(code: str, status: str, error: str | None = None) -> None:
    db = SessionLocal()
    try:
        provider = db.scalar(select(DataProvider).where(DataProvider.code == code))
        if provider:
            provider.last_status = status
            provider.last_error = error
            db.commit()
    finally:
        db.close()


async def ingest_earthquakes() -> None:
    try:
        client = USGSClient()
        events = await client.recent_earthquakes()
        db = SessionLocal()
        try:
            for event in events:
                # USGS time is epoch ms
                if isinstance(event.get("event_time"), (int, float)):
                    event["event_time"] = datetime.fromtimestamp(event["event_time"] / 1000, tz=UTC)
                upsert_hazard(db, event)
            _set_provider_status("usgs", "ok")
        finally:
            db.close()
        logger.info("Ingested %s earthquakes", len(events))
    except Exception as exc:
        logger.exception("Earthquake ingest failed")
        _set_provider_status("usgs", "error", str(exc))


async def ingest_eonet() -> None:
    try:
        client = EONETClient()
        events = await client.events()
        db = SessionLocal()
        try:
            for event in events:
                et = event.get("event_time")
                if isinstance(et, str):
                    try:
                        event["event_time"] = datetime.fromisoformat(et.replace("Z", "+00:00"))
                    except ValueError:
                        event["event_time"] = None
                upsert_hazard(db, event)
            _set_provider_status("nasa_eonet", "ok")
        finally:
            db.close()
    except Exception as exc:
        logger.exception("EONET ingest failed")
        _set_provider_status("nasa_eonet", "error", str(exc))


async def ingest_firms() -> None:
    settings = get_settings()
    if not settings.has_firms:
        _set_provider_status("nasa_firms", "skipped", "MAP_KEY missing")
        return
    try:
        client = FIRMSClient()
        events = await client.active_fires_world_24h()
        db = SessionLocal()
        try:
            for event in events:
                et = event.get("event_time")
                if isinstance(et, str):
                    try:
                        event["event_time"] = datetime.fromisoformat(et.replace("Z", "+00:00"))
                    except ValueError:
                        event["event_time"] = None
                upsert_hazard(db, event)
            _set_provider_status("nasa_firms", "ok")
        finally:
            db.close()
    except Exception as exc:
        logger.exception("FIRMS ingest failed")
        _set_provider_status("nasa_firms", "error", str(exc))


async def ingest_air_quality() -> None:
    settings = get_settings()
    if not settings.has_openaq:
        _set_provider_status("openaq", "skipped", "API key missing")
        return
    db = SessionLocal()
    try:
        count = await ingest_openaq_for_cities(db)
        _set_provider_status("openaq", "ok")
        logger.info("OpenAQ ingest stored %s readings", count)
    except Exception as exc:
        logger.exception("OpenAQ ingest failed")
        _set_provider_status("openaq", "error", str(exc))
    finally:
        db.close()


async def ingest_weather() -> None:
    settings = get_settings()
    if not settings.has_openweather:
        _set_provider_status("openweather", "skipped", "API key missing")
        return
    db = SessionLocal()
    try:
        count = await ingest_openweather_for_cities(db)
        _set_provider_status("openweather", "ok")
        logger.info("OpenWeather ingest stored %s rows", count)
    except Exception as exc:
        logger.exception("OpenWeather ingest failed")
        _set_provider_status("openweather", "error", str(exc))
    finally:
        db.close()


async def run_watchpoint_evaluation() -> None:
    db = SessionLocal()
    try:
        mark_stale(db)
        evaluate_watchpoints(db)
    finally:
        db.close()


def start_scheduler() -> None:
    settings = get_settings()
    if scheduler.running:
        return
    scheduler.add_job(ingest_earthquakes, "interval", seconds=settings.ingest_earthquakes_seconds, id="usgs")
    scheduler.add_job(ingest_eonet, "interval", seconds=settings.ingest_eonet_seconds, id="eonet")
    scheduler.add_job(ingest_firms, "interval", seconds=settings.ingest_firms_seconds, id="firms")
    scheduler.add_job(ingest_air_quality, "interval", seconds=settings.ingest_air_quality_seconds, id="openaq")
    scheduler.add_job(ingest_weather, "interval", seconds=settings.ingest_weather_seconds, id="openweather")
    scheduler.add_job(run_watchpoint_evaluation, "interval", seconds=900, id="watchpoints")
    # Kick once shortly after boot so live keys populate data without waiting a full interval
    boot_at = datetime.now(UTC) + timedelta(seconds=8)
    scheduler.add_job(ingest_air_quality, "date", run_date=boot_at, id="openaq-boot")
    scheduler.add_job(ingest_weather, "date", run_date=boot_at + timedelta(seconds=2), id="openweather-boot")
    scheduler.add_job(ingest_earthquakes, "date", run_date=boot_at + timedelta(seconds=4), id="usgs-boot")
    scheduler.add_job(ingest_eonet, "date", run_date=boot_at + timedelta(seconds=6), id="eonet-boot")
    scheduler.add_job(ingest_firms, "date", run_date=boot_at + timedelta(seconds=8), id="firms-boot")
    scheduler.start()
    logger.info("APScheduler started")


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
