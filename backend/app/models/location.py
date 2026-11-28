import enum
from typing import TYPE_CHECKING, Any
from uuid import UUID

from geoalchemy2 import Geography
from sqlalchemy import Boolean, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums_sql import pg_enum
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.air_quality import AirQualityData
    from app.models.city import City
    from app.models.provider import DataProvider


class LocationKind(str, enum.Enum):
    STATION = "station"
    MODELED_GRID = "modeled_grid"
    WATCHPOINT = "watchpoint"
    OTHER = "other"


class Location(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "locations"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(120), index=True, nullable=True)
    kind: Mapped[LocationKind] = mapped_column(pg_enum(LocationKind, "location_kind"), default=LocationKind.STATION)
    city_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("cities.id"), nullable=True)
    provider_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("data_providers.id"), nullable=True
    )
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Any | None] = mapped_column(Geography(geometry_type="POINT", srid=4326), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    city: Mapped["City | None"] = relationship(back_populates="locations")
    provider: Mapped["DataProvider | None"] = relationship(back_populates="locations")
    air_quality_readings: Mapped[list["AirQualityData"]] = relationship(back_populates="location")
