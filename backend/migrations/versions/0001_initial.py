"""initial schema with postgis

Revision ID: 0001_initial
Revises:
Create Date: 2026-11-19
"""

from typing import Sequence, Union

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    # create_type=False prevents SQLAlchemy from recreating enums during create_table
    user_role = postgresql.ENUM(
        "guest", "user", "moderator", "admin", name="user_role", create_type=False
    )
    location_kind = postgresql.ENUM(
        "station", "modeled_grid", "watchpoint", "other", name="location_kind", create_type=False
    )
    data_quality = postgresql.ENUM(
        "verified", "provisional", "estimated", "demo", "stale", name="data_quality_status", create_type=False
    )
    reading_origin = postgresql.ENUM(
        "measured", "modeled", "estimated", name="reading_origin", create_type=False
    )
    hazard_type = postgresql.ENUM(
        "earthquake",
        "wildfire",
        "flood",
        "storm",
        "volcano",
        "dust",
        "thermal",
        "other",
        name="hazard_type",
        create_type=False,
    )
    hazard_severity = postgresql.ENUM(
        "unknown", "low", "moderate", "high", "extreme", name="hazard_severity", create_type=False
    )
    hazard_status = postgresql.ENUM(
        "active", "closed", "stale", name="hazard_status", create_type=False
    )
    report_category = postgresql.ENUM(
        "smoke",
        "odor",
        "flooding",
        "fire",
        "dust",
        "pollution",
        "other",
        name="report_category",
        create_type=False,
    )
    report_status = postgresql.ENUM(
        "pending", "approved", "rejected", "suspicious", name="report_status", create_type=False
    )

    user_role.create(op.get_bind(), checkfirst=True)
    location_kind.create(op.get_bind(), checkfirst=True)
    data_quality.create(op.get_bind(), checkfirst=True)
    reading_origin.create(op.get_bind(), checkfirst=True)
    hazard_type.create(op.get_bind(), checkfirst=True)
    hazard_severity.create(op.get_bind(), checkfirst=True)
    hazard_status.create(op.get_bind(), checkfirst=True)
    report_category.create(op.get_bind(), checkfirst=True)
    report_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("role", user_role, nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("preferred_aqi_standard", sa.String(50), server_default="us_epa_2024"),
        sa.Column("sensitivity_preferences", postgresql.JSONB()),
        sa.Column("bio", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "data_providers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("website", sa.String(300)),
        sa.Column("description", sa.Text()),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("requires_api_key", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("last_status", sa.String(50), server_default="unknown"),
        sa.Column("last_error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_data_providers_code", "data_providers", ["code"], unique=True)

    op.create_table(
        "data_provider_licenses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("data_providers.id"), nullable=False),
        sa.Column("license_name", sa.String(200), nullable=False),
        sa.Column("license_url", sa.String(400)),
        sa.Column("allows_redistribution", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("attribution_text", sa.Text()),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "cities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("slug", sa.String(140), nullable=False),
        sa.Column("country_code", sa.String(3), server_default="PK"),
        sa.Column("region", sa.String(120)),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("geom", geoalchemy2.types.Geography(geometry_type="POINT", srid=4326)),
        sa.Column("description", sa.Text()),
        sa.Column("population", sa.Integer()),
        sa.Column("is_featured", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_cities_slug", "cities", ["slug"], unique=True)
    op.create_index("ix_cities_geom", "cities", ["geom"], postgresql_using="gist")

    op.create_table(
        "locations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("external_id", sa.String(120)),
        sa.Column("kind", location_kind),
        sa.Column("city_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cities.id")),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("data_providers.id")),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("geom", geoalchemy2.types.Geography(geometry_type="POINT", srid=4326)),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("is_demo", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_locations_geom", "locations", ["geom"], postgresql_using="gist")

    op.create_table(
        "air_quality_data",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("location_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("locations.id"), nullable=False),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("data_providers.id")),
        sa.Column("pollutant", sa.String(20), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(30), nullable=False),
        sa.Column("averaging_period", sa.String(40)),
        sa.Column("measured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("quality_status", data_quality),
        sa.Column("origin", reading_origin),
        sa.Column("source_license", sa.String(200)),
        sa.Column("aqi_results", postgresql.JSONB()),
        sa.Column("raw_payload", postgresql.JSONB()),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_aq_location_measured_at", "air_quality_data", ["location_id", "measured_at"])

    op.create_table(
        "environmental_hazards",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source", sa.String(50), nullable=False),
        sa.Column("external_id", sa.String(120), nullable=False),
        sa.Column("hazard_type", hazard_type, nullable=False),
        sa.Column("severity", hazard_severity),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("latitude", sa.Float()),
        sa.Column("longitude", sa.Float()),
        sa.Column("geom", geoalchemy2.types.Geometry(geometry_type="GEOMETRY", srid=4326)),
        sa.Column("event_time", sa.DateTime(timezone=True)),
        sa.Column("status", hazard_status),
        sa.Column("magnitude", sa.Float()),
        sa.Column("depth_km", sa.Float()),
        sa.Column("properties", postgresql.JSONB()),
        sa.Column("last_source_update", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_hazard_source_external", "environmental_hazards", ["source", "external_id"], unique=True)
    op.create_index("ix_hazards_geom", "environmental_hazards", ["geom"], postgresql_using="gist")

    op.create_table(
        "forecasts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("city_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cities.id")),
        sa.Column("location_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("locations.id")),
        sa.Column("provider_code", sa.String(50), nullable=False),
        sa.Column("forecast_type", sa.String(50), nullable=False),
        sa.Column("forecast_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("horizon_hours", sa.Integer(), nullable=False),
        sa.Column("temperature_c", sa.Float()),
        sa.Column("humidity", sa.Float()),
        sa.Column("wind_speed", sa.Float()),
        sa.Column("wind_direction", sa.Float()),
        sa.Column("pressure", sa.Float()),
        sa.Column("conditions", sa.String(120)),
        sa.Column("aqi_payload", postgresql.JSONB()),
        sa.Column("pollutants", postgresql.JSONB()),
        sa.Column("is_observation", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "watchpoints",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("geom", geoalchemy2.types.Geography(geometry_type="POINT", srid=4326)),
        sa.Column("alert_radius_m", sa.Float()),
        sa.Column("aqi_threshold", sa.Integer()),
        sa.Column("preferred_aqi_standard", sa.String(50)),
        sa.Column("is_enabled", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_watchpoints_geom", "watchpoints", ["geom"], postgresql_using="gist")

    op.create_table(
        "notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("is_read", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("dedupe_key", sa.String(200)),
        sa.Column("cooldown_until", sa.DateTime(timezone=True)),
        sa.Column("payload", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("category", report_category, nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("geom", geoalchemy2.types.Geography(geometry_type="POINT", srid=4326)),
        sa.Column("image_path", sa.String(400)),
        sa.Column("status", report_status),
        sa.Column("moderator_notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_reports_geom", "reports", ["geom"], postgresql_using="gist")

    op.create_table(
        "chat_conversations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("title", sa.String(200)),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "chat_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("conversation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chat_conversations.id"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("context_used", postgresql.JSONB()),
        sa.Column("used_fallback", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )


def downgrade() -> None:
    for table in [
        "chat_messages",
        "chat_conversations",
        "reports",
        "notifications",
        "watchpoints",
        "forecasts",
        "environmental_hazards",
        "air_quality_data",
        "locations",
        "cities",
        "data_provider_licenses",
        "data_providers",
        "users",
    ]:
        op.drop_table(table)
