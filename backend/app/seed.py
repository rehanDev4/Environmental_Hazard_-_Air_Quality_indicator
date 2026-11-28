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
from app.utils.geo import point_wkt


CITIES = [
    ("Lahore", "lahore", "PK", "Punjab", 31.5204, 74.3587, True, 13000000, "Major metropolitan city in Punjab, Pakistan."),
    ("Karachi", "karachi", "PK", "Sindh", 24.8607, 67.0011, True, 16000000, "Largest city and economic hub of Pakistan."),
    ("Islamabad", "islamabad", "PK", "Islamabad Capital Territory", 33.6844, 73.0479, True, 1200000, "Capital city of Pakistan."),
    ("Faisalabad", "faisalabad", "PK", "Punjab", 31.4504, 73.1350, True, 3600000, "Industrial city in Punjab."),
    ("Rawalpindi", "rawalpindi", "PK", "Punjab", 33.5651, 73.0169, True, 2400000, "Twin city to Islamabad."),
    ("Multan", "multan", "PK", "Punjab", 30.1575, 71.5249, True, 2200000, "Historic city in southern Punjab."),
    ("Peshawar", "peshawar", "PK", "Khyber Pakhtunkhwa", 34.0151, 71.5249, False, 2100000, "Capital of Khyber Pakhtunkhwa."),
    ("Delhi", "delhi", "IN", "Delhi", 28.6139, 77.2090, True, 18000000, "National Capital Territory of India."),
]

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

        # Cities (always) — demo stations/AQ/hazards only when demo_mode is on
        demo_provider = provider_rows["demo"]
        now = datetime.now(UTC)
        for name, slug, cc, region, lat, lon, featured, pop, desc in CITIES:
            city = db.scalar(select(City).where(City.slug == slug))
            if not city:
                city = City(
                    name=name,
                    slug=slug,
                    country_code=cc,
                    region=region,
                    latitude=lat,
                    longitude=lon,
                    geom=point_wkt(lon, lat),
                    is_featured=featured,
                    population=pop,
                    description=desc,
                )
                db.add(city)
                db.flush()

            if not settings.demo_mode:
                continue

            loc = db.scalar(select(Location).where(Location.external_id == f"demo-{slug}"))
            if not loc:
                loc = Location(
                    name=f"{name} Demo Station",
                    external_id=f"demo-{slug}",
                    kind=LocationKind.STATION,
                    city_id=city.id,
                    provider_id=demo_provider.id,
                    latitude=lat,
                    longitude=lon,
                    geom=point_wkt(lon, lat),
                    is_demo=True,
                    description="Labeled demonstration monitoring station",
                )
                db.add(loc)
                db.flush()

            pollutants = DEMO_AQ.get(slug, {"pm25": 50})
            for hour in range(24, -1, -3):
                measured_at = now - timedelta(hours=hour)
                for pollutant, base in pollutants.items():
                    # mild diurnal variation for charts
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
                    calc = calculate_all_standards({pollutant: {"value": value, "unit": "ug/m3"}}, data_quality="demo")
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
                            latitude=lat,
                            longitude=lon,
                            quality_status=DataQualityStatus.DEMO,
                            origin=ReadingOrigin.ESTIMATED,
                            source_license="Demonstration seed — not regulatory",
                            aqi_results=calc,
                            notes="DEMONSTRATION DATA",
                        )
                    )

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
