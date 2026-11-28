import enum
from datetime import datetime
from typing import Any

from geoalchemy2 import Geometry
from sqlalchemy import DateTime, Float, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums_sql import pg_enum
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class HazardType(str, enum.Enum):
    EARTHQUAKE = "earthquake"
    WILDFIRE = "wildfire"
    FLOOD = "flood"
    STORM = "storm"
    VOLCANO = "volcano"
    DUST = "dust"
    THERMAL = "thermal"
    OTHER = "other"


class HazardSeverity(str, enum.Enum):
    UNKNOWN = "unknown"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    EXTREME = "extreme"


class HazardStatus(str, enum.Enum):
    ACTIVE = "active"
    CLOSED = "closed"
    STALE = "stale"


class EnvironmentalHazard(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "environmental_hazards"
    __table_args__ = (
        Index("ix_hazard_source_external", "source", "external_id", unique=True),
        Index("ix_hazard_type_status", "hazard_type", "status"),
    )

    source: Mapped[str] = mapped_column(String(50), nullable=False)
    external_id: Mapped[str] = mapped_column(String(120), nullable=False)
    hazard_type: Mapped[HazardType] = mapped_column(pg_enum(HazardType, "hazard_type"), nullable=False)
    severity: Mapped[HazardSeverity] = mapped_column(
        pg_enum(HazardSeverity, "hazard_severity"), default=HazardSeverity.UNKNOWN
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    geom: Mapped[Any | None] = mapped_column(Geometry(geometry_type="GEOMETRY", srid=4326), nullable=True)
    event_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    status: Mapped[HazardStatus] = mapped_column(pg_enum(HazardStatus, "hazard_status"), default=HazardStatus.ACTIVE)
    magnitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    depth_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    properties: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    last_source_update: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
