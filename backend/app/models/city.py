from typing import TYPE_CHECKING, Any

from geoalchemy2 import Geography
from sqlalchemy import Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.location import Location


class City(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "cities"

    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(140), unique=True, nullable=False, index=True)
    country_code: Mapped[str] = mapped_column(String(3), default="PK", index=True)
    region: Mapped[str | None] = mapped_column(String(120), nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Any | None] = mapped_column(Geography(geometry_type="POINT", srid=4326), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    population: Mapped[int | None] = mapped_column(nullable=True)
    is_featured: Mapped[bool] = mapped_column(default=False)

    locations: Mapped[list["Location"]] = relationship(back_populates="city")
