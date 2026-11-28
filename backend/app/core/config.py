from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _strip_secret(value: object) -> object:
    """Normalize env secrets: trim whitespace and wrapping quotes."""
    if not isinstance(value, str):
        return value
    cleaned = value.strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in {"'", '"'}:
        cleaned = cleaned[1:-1].strip()
    return cleaned


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Environmental Hazards & Air Quality Tracker"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "change-me-to-a-long-random-string"
    access_token_expire_minutes: int = 1440
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    database_url: str = "postgresql+psycopg://eh_aqi:eh_aqi_secret@localhost:5432/eh_aqi"
    demo_mode: bool = True

    openaq_api_key: str = ""
    openweather_api_key: str = ""
    nasa_firms_map_key: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    ingest_air_quality_seconds: int = 1800
    ingest_weather_seconds: int = 3600
    ingest_earthquakes_seconds: int = 600
    ingest_eonet_seconds: int = 900
    ingest_firms_seconds: int = 3600

    upload_dir: str = "uploads"
    max_upload_mb: int = 5

    @field_validator(
        "secret_key",
        "openaq_api_key",
        "openweather_api_key",
        "nasa_firms_map_key",
        "gemini_api_key",
        "gemini_model",
        mode="before",
    )
    @classmethod
    def normalize_secrets(cls, value: object) -> object:
        return _strip_secret(value)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def has_openaq(self) -> bool:
        return bool(self.openaq_api_key.strip())

    @property
    def has_openweather(self) -> bool:
        return bool(self.openweather_api_key.strip())

    @property
    def has_firms(self) -> bool:
        return bool(self.nasa_firms_map_key.strip())

    @property
    def has_gemini(self) -> bool:
        return bool(self.gemini_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
