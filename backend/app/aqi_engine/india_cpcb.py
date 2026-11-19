"""India CPCB National Air Quality Index."""

from __future__ import annotations

from app.aqi_engine.common import IndexResult, pick_dominant, piecewise_aqi

# Breakpoints: (c_low, c_high, i_low, i_high) — concentrations in ug/m3 except CO (mg/m3)
PM25_BP = [
    (0, 30, 0, 50),
    (31, 60, 51, 100),
    (61, 90, 101, 200),
    (91, 120, 201, 300),
    (121, 250, 301, 400),
    (251, 500, 401, 500),
]

PM10_BP = [
    (0, 50, 0, 50),
    (51, 100, 51, 100),
    (101, 250, 101, 200),
    (251, 350, 201, 300),
    (351, 430, 301, 400),
    (431, 600, 401, 500),
]

NO2_BP = [
    (0, 40, 0, 50),
    (41, 80, 51, 100),
    (81, 180, 101, 200),
    (181, 280, 201, 300),
    (281, 400, 301, 400),
    (401, 1000, 401, 500),
]

SO2_BP = [
    (0, 40, 0, 50),
    (41, 80, 51, 100),
    (81, 380, 101, 200),
    (381, 800, 201, 300),
    (801, 1600, 301, 400),
    (1601, 2000, 401, 500),
]

# CO mg/m3
CO_BP = [
    (0, 1.0, 0, 50),
    (1.1, 2.0, 51, 100),
    (2.1, 10.0, 101, 200),
    (10.1, 17.0, 201, 300),
    (17.1, 34.0, 301, 400),
    (34.1, 50.0, 401, 500),
]

O3_BP = [
    (0, 50, 0, 50),
    (51, 100, 51, 100),
    (101, 168, 101, 200),
    (169, 208, 201, 300),
    (209, 748, 301, 400),
    (749, 1000, 401, 500),
]

NH3_BP = [
    (0, 200, 0, 50),
    (201, 400, 51, 100),
    (401, 800, 101, 200),
    (801, 1200, 201, 300),
    (1201, 1800, 301, 400),
    (1801, 2000, 401, 500),
]

PB_BP = [
    (0, 0.5, 0, 50),
    (0.6, 1.0, 51, 100),
    (1.1, 2.0, 101, 200),
    (2.1, 3.0, 201, 300),
    (3.1, 3.5, 301, 400),
    (3.6, 5.0, 401, 500),
]

CATEGORIES = [
    (50, "Good", "#00B050"),
    (100, "Satisfactory", "#92D050"),
    (200, "Moderately Polluted", "#FFFF00"),
    (300, "Poor", "#FF9900"),
    (400, "Very Poor", "#FF0000"),
    (500, "Severe", "#C00000"),
]


def category_for(aqi: float) -> tuple[str, str]:
    for upper, name, color in CATEGORIES:
        if aqi <= upper:
            return name, color
    return "Severe", "#C00000"


def calculate(pollutants: dict[str, float], units: dict[str, str] | None = None) -> IndexResult:
    units = units or {}
    sub: dict[str, float] = {}
    limitations: list[str] = []

    mapping = {
        "pm25": PM25_BP,
        "pm10": PM10_BP,
        "no2": NO2_BP,
        "so2": SO2_BP,
        "o3": O3_BP,
        "nh3": NH3_BP,
        "pb": PB_BP,
    }

    for key, bps in mapping.items():
        if key not in pollutants:
            continue
        val = piecewise_aqi(pollutants[key], bps)
        if val is not None:
            sub[key] = val

    if "co" in pollutants:
        co = pollutants["co"]
        # convert ug/m3 -> mg/m3 if needed
        if units.get("co", "ug/m3") == "ug/m3" and co > 50:
            co = co / 1000.0
            limitations.append("CO converted from ug/m3 to mg/m3 for CPCB breakpoints.")
        val = piecewise_aqi(co, CO_BP)
        if val is not None:
            sub["co"] = val

    missing = [p for p in ["pm10", "pm25", "no2", "so2", "co", "o3", "nh3", "pb"] if p not in pollutants]
    if missing:
        limitations.append(f"CPCB incomplete coverage: missing {', '.join(missing)}.")

    if not sub:
        return IndexResult(
            standard="india_cpcb",
            value=None,
            category=None,
            color=None,
            limitations=limitations or ["No pollutants available for CPCB AQI."],
        )

    overall = max(sub.values())
    cat, color = category_for(overall)
    return IndexResult(
        standard="india_cpcb",
        value=overall,
        category=cat,
        color=color,
        dominant_pollutant=pick_dominant(sub),
        sub_indices=sub,
        limitations=limitations,
    )
