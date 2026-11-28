import enum
from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums_sql import pg_enum
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class DataQualityStatus(str, enum.Enum):
    VERIFIED = "verified"
    PROVISIONAL = "provisional"
    ESTIMATED = "estimated"
    DEMO = "demo"
    STALE = "stale"


class ReadingOrigin(str, enum.Enum):
    MEASURED = "measured"
    MODELED = "modeled"
    ESTIMATED = "estimated"


class AirQualityData(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "air_quality_data"
    __table_args__ = (
        Index("ix_aq_location_measured_at", "location_id", "measured_at"),
        Index("ix_aq_pollutant_measured_at", "pollutant", "measured_at"),
    )

    location_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("locations.id"), nullable=False)
    provider_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("data_providers.id"))
    pollutant: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False, default="ug/m3")
    averaging_period: Mapped[str | None] = mapped_column(String(40), nullable=True)
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    quality_status: Mapped[DataQualityStatus] = mapped_column(
        pg_enum(DataQualityStatus, "data_quality_status"), default=DataQualityStatus.PROVISIONAL
    )
    origin: Mapped[ReadingOrigin] = mapped_column(
        pg_enum(ReadingOrigin, "reading_origin"), default=ReadingOrigin.MEASURED
    )
    source_license: Mapped[str | None] = mapped_column(String(200), nullable=True)
    aqi_results: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    raw_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    location = relationship("Location", back_populates="air_quality_readings")
