"""European Environment Agency air quality index (hourly bands)."""

from __future__ import annotations

from app.aqi_engine.common import IndexResult, pick_dominant

# Band upper bounds ug/m3 for categories 1..6
# Good, Fair, Moderate, Poor, Very Poor, Extremely Poor
BANDS = {
    "pm25": [10, 20, 25, 50, 75, 800],
    "pm10": [20, 40, 50, 100, 150, 1200],
    "no2": [40, 90, 120, 230, 340, 1000],
    "o3": [50, 100, 130, 240, 380, 800],
    "so2": [100, 200, 350, 500, 750, 1250],
}

CATEGORIES = [
    (1, "Good", "#50F0E6"),
    (2, "Fair", "#50CCAA"),
    (3, "Moderate", "#F0E641"),
    (4, "Poor", "#FF5050"),
    (5, "Very Poor", "#960032"),
    (6, "Extremely Poor", "#7D2181"),
]


def _band_for(pollutant: str, value: float) -> int | None:
    bounds = BANDS.get(pollutant)
    if not bounds:
        return None
    for idx, upper in enumerate(bounds, start=1):
        if value <= upper:
            return idx
    return 6


def calculate(pollutants: dict[str, float], units: dict[str, str] | None = None) -> IndexResult:
    _ = units
    sub: dict[str, float] = {}
    limitations: list[str] = []
    supported = {"pm25", "pm10", "no2", "o3", "so2"}
    missing = sorted(supported - set(pollutants))
    if missing:
        limitations.append(f"Incomplete pollutant coverage for EEA: missing {', '.join(missing)}.")

    for key in supported:
        if key not in pollutants:
            continue
        band = _band_for(key, pollutants[key])
        if band is not None:
            sub[key] = float(band)

    if not sub:
        return IndexResult(
            standard="eea",
            value=None,
            category=None,
            color=None,
            limitations=limitations or ["No pollutants available for EEA AQI."],
        )

    overall = int(max(sub.values()))
    level, name, color = CATEGORIES[overall - 1]
    return IndexResult(
        standard="eea",
        value=float(level),
        category=name,
        color=color,
        dominant_pollutant=pick_dominant(sub),
        sub_indices=sub,
        limitations=limitations,
        metadata={"scale": "1-6 hourly bands", "note": "Overall index is worst pollutant band."},
    )
