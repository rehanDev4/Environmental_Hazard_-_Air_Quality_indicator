"""US EPA AQI with revised PM2.5 breakpoints effective May 2024."""

from __future__ import annotations

from app.aqi_engine.common import IndexResult, pick_dominant, piecewise_aqi

# Concentration breakpoints (ug/m3 unless noted) -> AQI bands
# PM2.5: 2024 revision
PM25_BP = [
    (0.0, 9.0, 0, 50),
    (9.1, 35.4, 51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 125.4, 151, 200),
    (125.5, 225.4, 201, 300),
    (225.5, 325.4, 301, 400),
    (325.5, 500.4, 401, 500),
]

PM10_BP = [
    (0, 54, 0, 50),
    (55, 154, 51, 100),
    (155, 254, 101, 150),
    (255, 354, 151, 200),
    (355, 424, 201, 300),
    (425, 504, 301, 400),
    (505, 604, 401, 500),
]

# O3 8-hour ppm
O3_8HR_BP = [
    (0.000, 0.054, 0, 50),
    (0.055, 0.070, 51, 100),
    (0.071, 0.085, 101, 150),
    (0.086, 0.105, 151, 200),
    (0.106, 0.200, 201, 300),
]

# CO 8-hour ppm
CO_BP = [
    (0.0, 4.4, 0, 50),
    (4.5, 9.4, 51, 100),
    (9.5, 12.4, 101, 150),
    (12.5, 15.4, 151, 200),
    (15.5, 30.4, 201, 300),
    (30.5, 40.4, 301, 400),
    (40.5, 50.4, 401, 500),
]

# SO2 1-hour ppb
SO2_BP = [
    (0, 35, 0, 50),
    (36, 75, 51, 100),
    (76, 185, 101, 150),
    (186, 304, 151, 200),
    (305, 604, 201, 300),
    (605, 804, 301, 400),
    (805, 1004, 401, 500),
]

# NO2 1-hour ppb
NO2_BP = [
    (0, 53, 0, 50),
    (54, 100, 51, 100),
    (101, 360, 101, 150),
    (361, 649, 151, 200),
    (650, 1249, 201, 300),
    (1250, 1649, 301, 400),
    (1650, 2049, 401, 500),
]

EPA_COLORS = {
    "Good": "#00E400",
    "Moderate": "#FFFF00",
    "Unhealthy for Sensitive Groups": "#FF7E00",
    "Unhealthy": "#FF0000",
    "Very Unhealthy": "#8F3F97",
    "Hazardous": "#7E0023",
}


def category_for(aqi: float) -> str:
    if aqi <= 50:
        return "Good"
    if aqi <= 100:
        return "Moderate"
    if aqi <= 150:
        return "Unhealthy for Sensitive Groups"
    if aqi <= 200:
        return "Unhealthy"
    if aqi <= 300:
        return "Very Unhealthy"
    return "Hazardous"


def _ug_to_ppb_no2(ug: float) -> float:
    # Approximate at 25C, 1 atm: NO2 ug/m3 / 1.88 ≈ ppb
    return ug / 1.88


def _ug_to_ppb_so2(ug: float) -> float:
    return ug / 2.62


def _ug_to_ppm_co(ug: float) -> float:
    return ug / 1145.0


def _ug_to_ppm_o3(ug: float) -> float:
    return ug / 1960.0


def calculate(pollutants: dict[str, float], units: dict[str, str] | None = None) -> IndexResult:
    units = units or {}
    sub: dict[str, float] = {}
    limitations: list[str] = []

    if "pm25" in pollutants:
        val = piecewise_aqi(pollutants["pm25"], PM25_BP)
        if val is not None:
            sub["pm25"] = val

    if "pm10" in pollutants:
        val = piecewise_aqi(pollutants["pm10"], PM10_BP)
        if val is not None:
            sub["pm10"] = val

    if "o3" in pollutants:
        o3 = pollutants["o3"]
        if units.get("o3", "ug/m3") == "ug/m3":
            o3 = _ug_to_ppm_o3(o3)
            limitations.append("O3 converted from ug/m3 to ppm using approximate factor; 8-hour average assumed.")
        val = piecewise_aqi(o3, O3_8HR_BP)
        if val is not None:
            sub["o3"] = val

    if "co" in pollutants:
        co = pollutants["co"]
        if units.get("co", "ug/m3") == "ug/m3":
            co = _ug_to_ppm_co(co)
            limitations.append("CO converted from ug/m3 to ppm using approximate factor.")
        val = piecewise_aqi(co, CO_BP)
        if val is not None:
            sub["co"] = val

    if "so2" in pollutants:
        so2 = pollutants["so2"]
        if units.get("so2", "ug/m3") == "ug/m3":
            so2 = _ug_to_ppb_so2(so2)
        val = piecewise_aqi(so2, SO2_BP)
        if val is not None:
            sub["so2"] = val

    if "no2" in pollutants:
        no2 = pollutants["no2"]
        if units.get("no2", "ug/m3") == "ug/m3":
            no2 = _ug_to_ppb_no2(no2)
        val = piecewise_aqi(no2, NO2_BP)
        if val is not None:
            sub["no2"] = val

    if not sub:
        return IndexResult(
            standard="us_epa_2024",
            value=None,
            category=None,
            color=None,
            limitations=["No pollutants available for US EPA AQI calculation."],
        )

    overall = max(sub.values())
    cat = category_for(overall)
    return IndexResult(
        standard="us_epa_2024",
        value=overall,
        category=cat,
        color=EPA_COLORS[cat],
        dominant_pollutant=pick_dominant(sub),
        sub_indices=sub,
        limitations=limitations,
        metadata={"breakpoint_revision": "PM2.5 May 2024"},
    )
