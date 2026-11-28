import enum
from typing import Any
from uuid import UUID

from geoalchemy2 import Geography
from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums_sql import pg_enum
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class ReportCategory(str, enum.Enum):
    SMOKE = "smoke"
    ODOR = "odor"
    FLOODING = "flooding"
    FIRE = "fire"
    DUST = "dust"
    POLLUTION = "pollution"
    OTHER = "other"


class ReportStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPICIOUS = "suspicious"


class Report(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "reports"

    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    category: Mapped[ReportCategory] = mapped_column(pg_enum(ReportCategory, "report_category"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Any | None] = mapped_column(Geography(geometry_type="POINT", srid=4326), nullable=True)
    image_path: Mapped[str | None] = mapped_column(String(400), nullable=True)
    status: Mapped[ReportStatus] = mapped_column(
        pg_enum(ReportStatus, "report_status"), default=ReportStatus.PENDING, index=True
    )
    moderator_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    user = relationship("User", back_populates="reports")
