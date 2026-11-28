from typing import Any
from uuid import UUID

from geoalchemy2 import Geography
from sqlalchemy import Boolean, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Watchpoint(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "watchpoints"

    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Any | None] = mapped_column(Geography(geometry_type="POINT", srid=4326), nullable=True)
    alert_radius_m: Mapped[float] = mapped_column(Float, default=5000.0)
    aqi_threshold: Mapped[int] = mapped_column(default=100)
    preferred_aqi_standard: Mapped[str] = mapped_column(String(50), default="us_epa_2024")
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    user = relationship("User", back_populates="watchpoints")
