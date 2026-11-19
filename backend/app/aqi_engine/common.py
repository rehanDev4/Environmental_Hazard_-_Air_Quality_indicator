from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


POLLUTANT_ALIASES = {
    "pm25": "pm25",
    "pm2.5": "pm25",
    "pm2_5": "pm25",
    "pm10": "pm10",
    "no2": "no2",
    "so2": "so2",
    "o3": "o3",
    "co": "co",
    "nh3": "nh3",
    "pb": "pb",
}


@dataclass
class PollutantReading:
    pollutant: str
    value: float
    unit: str = "ug/m3"
    averaging_period: str | None = None


@dataclass
class IndexResult:
    standard: str
    value: float | None
    category: str | None
    color: str | None
    dominant_pollutant: str | None = None
    sub_indices: dict[str, float] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "standard": self.standard,
            "value": self.value,
            "category": self.category,
            "color": self.color,
            "dominant_pollutant": self.dominant_pollutant,
            "sub_indices": self.sub_indices,
            "limitations": self.limitations,
            "metadata": self.metadata,
        }


def normalize_pollutant_key(key: str) -> str:
    return POLLUTANT_ALIASES.get(key.lower().replace(" ", ""), key.lower())


def piecewise_aqi(
    concentration: float,
    breakpoints: list[tuple[float, float, float, float]],
) -> float | None:
    """Piecewise-linear AQI interpolation.

    Each breakpoint tuple: (c_low, c_high, i_low, i_high)
    """
    for c_low, c_high, i_low, i_high in breakpoints:
        if c_low <= concentration <= c_high:
            if c_high == c_low:
                return i_high
            return round(((i_high - i_low) / (c_high - c_low)) * (concentration - c_low) + i_low)
    return None


def pick_dominant(sub_indices: dict[str, float]) -> str | None:
    if not sub_indices:
        return None
    return max(sub_indices.items(), key=lambda item: item[1])[0]
