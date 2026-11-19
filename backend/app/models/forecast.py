from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Forecast(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "forecasts"

    city_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("cities.id"), nullable=True)
    location_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("locations.id"), nullable=True)
    provider_code: Mapped[str] = mapped_column(String(50), nullable=False, default="openweather")
    forecast_type: Mapped[str] = mapped_column(String(50), nullable=False)  # weather | air_quality
    forecast_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    horizon_hours: Mapped[int] = mapped_column(nullable=False, default=1)
    temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_speed: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_direction: Mapped[float | None] = mapped_column(Float, nullable=True)
    pressure: Mapped[float | None] = mapped_column(Float, nullable=True)
    conditions: Mapped[str | None] = mapped_column(String(120), nullable=True)
    aqi_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    pollutants: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_observation: Mapped[bool] = mapped_column(default=False)  # False = forecast
