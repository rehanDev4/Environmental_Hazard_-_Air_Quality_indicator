"""Pakistan / Punjab PEQS ratio index and operational 7-band dashboard scale."""

from __future__ import annotations

from app.aqi_engine.common import IndexResult, pick_dominant

# Statutory PEQS limits (ug/m3 unless noted). Configurable assumptions documented.
# Sources: Pakistan Environmental Quality Standards ambient air (commonly cited values).
PEQS_LIMITS_UG_M3 = {
    "pm25": 35.0,  # 24h (assumption: commonly cited PEQS PM2.5 24h)
    "pm10": 150.0,  # 24h
    "no2": 80.0,  # 24h
    "so2": 120.0,  # 24h
    "o3": 130.0,  # 1h
    "co": 10000.0,  # 8h as ug/m3 (~9 ppm)
    "pb": 1.5,  # annual/24h cited limit
}

# Operational seven-band Punjab dashboard scale (0-500 style)
BANDS = [
    (0, 50, "Good", "#00E400"),
    (51, 100, "Satisfactory", "#FFFF00"),
    (101, 150, "Moderate", "#FF7E00"),
    (151, 200, "Unhealthy for Sensitive Groups", "#FF0000"),
    (201, 300, "Unhealthy", "#8F3F97"),
    (301, 400, "Very Unhealthy", "#7E0023"),
    (401, 500, "Hazardous", "#4C0016"),
]


def _band(index: float) -> tuple[str, str]:
    for low, high, name, color in BANDS:
        if low <= index <= high:
            return name, color
    if index > 500:
        return "Hazardous", "#4C0016"
    return "Good", "#00E400"


def calculate(pollutants: dict[str, float], units: dict[str, str] | None = None) -> IndexResult:
    _ = units
    sub: dict[str, float] = {}
    limitations: list[str] = [
        "Statutory PEQS Index = (Measured / PEQS Limit) × 100; distinct from operational 7-band dashboard.",
        "PEQS limit table is configurable; verify against latest official gazette before regulatory use.",
    ]

    for pollutant, value in pollutants.items():
        limit = PEQS_LIMITS_UG_M3.get(pollutant)
        if limit and limit > 0:
            sub[pollutant] = round((value / limit) * 100, 1)

    if not sub:
        return IndexResult(
            standard="punjab_peqs",
            value=None,
            category=None,
            color=None,
            limitations=limitations + ["No pollutants with configured PEQS limits."],
        )

    peqs_index = max(sub.values())
    # Map ratio index onto 0-500 operational scale for dashboard display
    # 100 = at limit → Satisfactory upper; scale linearly capped at 500
    operational = min(500.0, round(peqs_index * 1.0))
    category, color = _band(operational)

    return IndexResult(
        standard="punjab_peqs",
        value=operational,
        category=category,
        color=color,
        dominant_pollutant=pick_dominant(sub),
        sub_indices=sub,
        limitations=limitations,
        metadata={
            "statutory_peqs_index": peqs_index,
            "operational_scale": "0-500 seven-band",
            "limits_ug_m3": PEQS_LIMITS_UG_M3,
        },
    )
