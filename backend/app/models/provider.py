from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.location import Location


class DataProvider(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "data_providers"

    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    website: Mapped[str | None] = mapped_column(String(300), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    requires_api_key: Mapped[bool] = mapped_column(Boolean, default=False)
    last_status: Mapped[str] = mapped_column(String(50), default="unknown")
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    licenses: Mapped[list["DataProviderLicense"]] = relationship(
        back_populates="provider", cascade="all, delete-orphan"
    )
    locations: Mapped[list["Location"]] = relationship(back_populates="provider")


class DataProviderLicense(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "data_provider_licenses"

    provider_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("data_providers.id"), nullable=False)
    license_name: Mapped[str] = mapped_column(String(200), nullable=False)
    license_url: Mapped[str | None] = mapped_column(String(400), nullable=True)
    allows_redistribution: Mapped[bool] = mapped_column(Boolean, default=True)
    attribution_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    provider: Mapped["DataProvider"] = relationship(back_populates="licenses")
