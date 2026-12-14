"""Seed demonstration data for local/demo mode. Safe to re-run."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select, text

from app.aqi_engine.service import calculate_all_standards
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models import (
    AirQualityData,
    City,
    DataProvider,
    DataProviderLicense,
    EnvironmentalHazard,
    Location,
    User,
)
from app.models.air_quality import DataQualityStatus, ReadingOrigin
from app.models.hazard import HazardSeverity, HazardStatus, HazardType
from app.models.location import LocationKind
from app.models.user import UserRole
from app.services.geonames_catalog import load_catalog_cities, world_cities_priority_slugs
from app.utils.geo import point_wkt


# Demo pollutant snapshots (ug/m3) — clearly labeled as demonstration
DEMO_AQ = {
    "lahore": {"pm25": 112, "pm10": 180, "no2": 48, "so2": 18, "o3": 62, "co": 900},
    "karachi": {"pm25": 78, "pm10": 140, "no2": 40, "so2": 14, "o3": 55, "co": 700},
    "islamabad": {"pm25": 64, "pm10": 110, "no2": 32, "so2": 12, "o3": 58, "co": 600},
    "faisalabad": {"pm25": 95, "pm10": 160, "no2": 44, "so2": 16, "o3": 50, "co": 800},
    "rawalpindi": {"pm25": 70, "pm10": 125, "no2": 35, "so2": 13, "o3": 60, "co": 650},
    "multan": {"pm25": 88, "pm10": 150, "no2": 38, "so2": 15, "o3": 48, "co": 720},
    "peshawar": {"pm25": 82, "pm10": 145, "no2": 36, "so2": 14, "o3": 52, "co": 680},
    "delhi": {"pm25": 140, "pm10": 220, "no2": 55, "so2": 20, "o3": 70, "co": 1100},
}


def WKTElement(wkt: str, srid: int = 4326):
    """Used by bootstrap_local (may be monkeypatched to plain text)."""
    from geoalchemy2 import WKTElement as GeoWKT

    return GeoWKT(wkt, srid=srid)


def ensure_extensions(conn) -> None:
    conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))


def seed(*, skip_create: bool = False) -> None:
    if not skip_create:
        with engine.connect() as conn:
            try:
                with conn.begin():
                    ensure_extensions(conn)
            except Exception:
                # PostGIS may be unavailable in local Postgres-only installs
                pass
            with conn.begin():
                Base.metadata.create_all(bind=conn)

    settings = get_settings()
    db = SessionLocal()
    try:
        # Providers
        providers = {
            "openaq": ("OpenAQ", "https://openaq.org", True),
            "openweather": ("OpenWeather", "https://openweathermap.org", True),
            "usgs": ("USGS Earthquake Hazards", "https://earthquake.usgs.gov", False),
            "nasa_eonet": ("NASA EONET", "https://eonet.gsfc.nasa.gov", False),
            "nasa_firms": ("NASA FIRMS", "https://firms.modaps.eosdis.nasa.gov", True),
            "demo": ("Demonstration Seed", None, False),
        }
        provider_rows: dict[str, DataProvider] = {}
        for code, (name, website, needs_key) in providers.items():
            row = db.scalar(select(DataProvider).where(DataProvider.code == code))
            if not row:
                row = DataProvider(
                    code=code,
                    name=name,
                    website=website,
                    requires_api_key=needs_key,
                    last_status="seeded",
                    description="Seeded provider metadata",
                )
                db.add(row)
                db.flush()
                db.add(
                    DataProviderLicense(
                        provider_id=row.id,
                        license_name="See provider terms",
                        attribution_text=f"Data attribution: {name}",
                        allows_redistribution=True,
                    )
                )
            provider_rows[code] = row

        # Users
        admin = db.scalar(select(User).where(User.email == "admin@eh-aqi.local"))
        if not admin:
            db.add(
                User(
                    email="admin@eh-aqi.local",
                    hashed_password=hash_password("Admin123!"),
                    full_name="System Administrator",
                    role=UserRole.ADMIN,
                )
            )
        demo_user = db.scalar(select(User).where(User.email == "demo@eh-aqi.local"))
        if not demo_user:
            db.add(
                User(
                    email="demo@eh-aqi.local",
                    hashed_password=hash_password("Demo1234!"),
                    full_name="Demo Citizen",
                    role=UserRole.USER,
                )
            )

        # Cities: GeoNames cities15000 (all countries) with featured subset for scheduled ingest
        demo_provider = provider_rows["demo"]
        now = datetime.now(UTC)
        catalog = load_catalog_cities()
        priority_slugs = world_cities_priority_slugs()
        batch = 0
        for row in catalog:
            slug = row["slug"]
            featured = bool(row.get("is_featured")) or slug in priority_slugs
            city = db.scalar(select(City).where(City.slug == slug))
            if not city:
                city = City(
                    name=row["name"],
                    slug=slug,
                    country_code=row["country_code"],
                    region=row.get("region"),
                    latitude=row["latitude"],
                    longitude=row["longitude"],
                    geom=point_wkt(row["longitude"], row["latitude"]),
                    is_featured=featured,
                    population=row.get("population"),
                    description=row.get("description"),
                )
                db.add(city)
            else:
                city.name = row["name"]
                city.country_code = row["country_code"]
                city.region = row.get("region")
                city.latitude = row["latitude"]
                city.longitude = row["longitude"]
                city.geom = point_wkt(row["longitude"], row["latitude"])
                city.population = row.get("population")
                city.is_featured = featured
                if row.get("description"):
                    city.description = row["description"]
            batch += 1
            if batch % 500 == 0:
                db.flush()

        db.flush()

        # Demo stations/AQ only for curated DEMO_AQ slugs when demo_mode is on
        if settings.demo_mode:
            for slug, pollutants in DEMO_AQ.items():
                city = db.scalar(select(City).where(City.slug == slug))
                if not city:
                    continue
                loc = db.scalar(select(Location).where(Location.external_id == f"demo-{slug}"))
                if not loc:
                    loc = Location(
                        name=f"{city.name} Demo Station",
                        external_id=f"demo-{slug}",
                        kind=LocationKind.STATION,
                        city_id=city.id,
                        provider_id=demo_provider.id,
                        latitude=city.latitude,
                        longitude=city.longitude,
                        geom=point_wkt(city.longitude, city.latitude),
                        is_demo=True,
                        description="Labeled demonstration monitoring station",
                    )
                    db.add(loc)
                    db.flush()

                for hour in range(24, -1, -3):
                    measured_at = now - timedelta(hours=hour)
                    for pollutant, base in pollutants.items():
                        value = round(base * (1 + 0.05 * ((hour % 6) - 3) / 3), 2)
                        exists = db.scalar(
                            select(AirQualityData).where(
                                AirQualityData.location_id == loc.id,
                                AirQualityData.pollutant == pollutant,
                                AirQualityData.measured_at == measured_at,
                            )
                        )
                        if exists:
                            continue
                        calc = calculate_all_standards(
                            {pollutant: {"value": value, "unit": "ug/m3"}}, data_quality="demo"
                        )
                        db.add(
                            AirQualityData(
                                location_id=loc.id,
                                provider_id=demo_provider.id,
                                pollutant=pollutant,
                                value=value,
                                unit="ug/m3",
                                averaging_period="1h",
                                measured_at=measured_at,
                                ingested_at=now,
                                latitude=city.latitude,
                                longitude=city.longitude,
                                quality_status=DataQualityStatus.DEMO,
                                origin=ReadingOrigin.ESTIMATED,
                                source_license="Demonstration seed — not regulatory",
                                aqi_results=calc,
                                notes="DEMONSTRATION DATA",
                            )
                        )

        if not settings.demo_mode:
            # Idempotent cleanup of leftover demo artifacts from prior demo_mode runs
            for loc in db.scalars(select(Location).where(Location.is_demo.is_(True))).all():
                loc.is_active = False
            for hazard in db.scalars(
                select(EnvironmentalHazard).where(EnvironmentalHazard.source == "demo")
            ).all():
                hazard.status = HazardStatus.CLOSED

        if settings.demo_mode:
            # Demo hazards near Pakistan
            demo_hazards = [
                {
                    "source": "demo",
                    "external_id": "demo-eq-1",
                    "hazard_type": HazardType.EARTHQUAKE,
                    "severity": HazardSeverity.MODERATE,
                    "title": "Demo M4.8 earthquake — Hindu Kush region",
                    "description": "Labeled demonstration earthquake event",
                    "latitude": 36.2,
                    "longitude": 70.8,
                    "magnitude": 4.8,
                    "depth_km": 90.0,
                    "event_time": now - timedelta(hours=5),
                    "status": HazardStatus.ACTIVE,
                },
                {
                    "source": "demo",
                    "external_id": "demo-dust-1",
                    "hazard_type": HazardType.DUST,
                    "severity": HazardSeverity.HIGH,
                    "title": "Demo dust / haze event — Punjab",
                    "description": "Labeled demonstration dust event affecting Punjab air quality",
                    "latitude": 31.4,
                    "longitude": 74.2,
                    "event_time": now - timedelta(hours=12),
                    "status": HazardStatus.ACTIVE,
                },
                {
                    "source": "demo",
                    "external_id": "demo-flood-1",
                    "hazard_type": HazardType.FLOOD,
                    "severity": HazardSeverity.MODERATE,
                    "title": "Demo flood advisory — southern Punjab",
                    "description": "Labeled demonstration flood polygon centroid",
                    "latitude": 29.4,
                    "longitude": 71.7,
                    "event_time": now - timedelta(days=1),
                    "status": HazardStatus.ACTIVE,
                },
            ]
            for payload in demo_hazards:
                existing = db.scalar(
                    select(EnvironmentalHazard).where(
                        EnvironmentalHazard.source == payload["source"],
                        EnvironmentalHazard.external_id == payload["external_id"],
                    )
                )
                if existing:
                    continue
                lat, lon = payload["latitude"], payload["longitude"]
                db.add(
                    EnvironmentalHazard(
                        **payload,
                        geom=point_wkt(lon, lat),
                        last_source_update=now,
                        properties={"is_demo": True},
                    )
                )

        db.commit()
        mode = "demo data included" if settings.demo_mode else "bootstrap only (demo AQ/hazards skipped)"
        print(f"Seed completed successfully ({mode}).")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
