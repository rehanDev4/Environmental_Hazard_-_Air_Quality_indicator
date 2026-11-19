from pydantic import BaseModel, Field


class WatchpointCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    alert_radius_m: float = Field(default=5000, gt=0, le=500_000)
    aqi_threshold: int = Field(default=100, ge=0, le=500)
    preferred_aqi_standard: str = "us_epa_2024"
    is_enabled: bool = True


class WatchpointUpdate(BaseModel):
    name: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    alert_radius_m: float | None = Field(default=None, gt=0, le=500_000)
    aqi_threshold: int | None = Field(default=None, ge=0, le=500)
    preferred_aqi_standard: str | None = None
    is_enabled: bool | None = None
