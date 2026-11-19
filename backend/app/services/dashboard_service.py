from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.city import City
from app.models.hazard import EnvironmentalHazard, HazardStatus
from app.models.notification import Notification
from app.models.report import Report, ReportStatus
from app.services.air_quality_service import get_current_for_city
from app.services.city_service import city_rankings, list_cities


def dashboard_summary(db: Session) -> dict:
    lahore = get_current_for_city(db, "lahore")
    rankings = city_rankings(db, limit=6)
    hazards = db.scalars(
        select(EnvironmentalHazard)
        .where(EnvironmentalHazard.status == HazardStatus.ACTIVE)
        .order_by(EnvironmentalHazard.event_time.desc().nullslast())
        .limit(8)
    ).all()
    cities = list_cities(db, country="PK")

    weather = {
        "temperature_c": 28.0,
        "humidity": 42,
        "wind_speed": 3.2,
        "wind_direction": 220,
        "pressure": 1008,
        "conditions": "Haze",
        "is_demo": True,
        "source": "demonstration seed",
    }

    return {
        "is_demo": True if not lahore or lahore.get("is_demo") else False,
        "focus_city": lahore,
        "weather": weather,
        "rankings": rankings,
        "active_hazards": [
            {
                "id": str(h.id),
                "title": h.title,
                "hazard_type": h.hazard_type.value,
                "severity": h.severity.value,
                "latitude": h.latitude,
                "longitude": h.longitude,
                "event_time": h.event_time.isoformat() if h.event_time else None,
            }
            for h in hazards
        ],
        "cities": cities[:8],
        "stats": {
            "cities": db.scalar(select(func.count()).select_from(City)) or 0,
            "active_hazards": db.scalar(
                select(func.count()).where(EnvironmentalHazard.status == HazardStatus.ACTIVE)
            )
            or 0,
            "pending_reports": db.scalar(select(func.count()).where(Report.status == ReportStatus.PENDING)) or 0,
        },
    }


def admin_statistics(db: Session) -> dict:
    from app.models.city import City
    from app.models.location import Location
    from app.models.provider import DataProvider
    from app.models.user import User

    return {
        "users": db.scalar(select(func.count()).select_from(User)),
        "cities": db.scalar(select(func.count()).select_from(City)),
        "stations": db.scalar(select(func.count()).select_from(Location)),
        "hazards_active": db.scalar(select(func.count()).where(EnvironmentalHazard.status == HazardStatus.ACTIVE)),
        "reports_pending": db.scalar(select(func.count()).where(Report.status == ReportStatus.PENDING)),
        "notifications": db.scalar(select(func.count()).select_from(Notification)),
        "providers": [
            {
                "code": p.code,
                "name": p.name,
                "is_active": p.is_active,
                "last_status": p.last_status,
                "last_error": p.last_error,
            }
            for p in db.scalars(select(DataProvider)).all()
        ],
    }
