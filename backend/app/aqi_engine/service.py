from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.aqi_engine import india_cpcb, punjab_peqs, us_epa_2024
from app.aqi_engine import eea as eea_engine
from app.aqi_engine.common import normalize_pollutant_key


def _normalize_input(
    pollutants: dict[str, Any],
) -> tuple[dict[str, float], dict[str, str], dict[str, Any]]:
    values: dict[str, float] = {}
    units: dict[str, str] = {}
    rich: dict[str, Any] = {}

    for raw_key, raw_val in pollutants.items():
        key = normalize_pollutant_key(raw_key)
        if isinstance(raw_val, dict):
            if raw_val.get("value") is None:
                continue
            values[key] = float(raw_val["value"])
            units[key] = str(raw_val.get("unit", "ug/m3"))
            rich[key] = {
                "value": values[key],
                "unit": units[key],
                "averaging_period": raw_val.get("averaging_period"),
            }
        else:
            values[key] = float(raw_val)
            units[key] = "ug/m3"
            rich[key] = {"value": values[key], "unit": "ug/m3"}
    return values, units, rich


def calculate_all_standards(
    pollutants: dict[str, Any],
    *,
    data_quality: str = "provisional",
) -> dict[str, Any]:
    values, units, rich = _normalize_input(pollutants)

    indices = {
        "us_epa_2024": us_epa_2024.calculate(values, units).to_dict(),
        "eea": eea_engine.calculate(values, units).to_dict(),
        "punjab_peqs": punjab_peqs.calculate(values, units).to_dict(),
        "india_cpcb": india_cpcb.calculate(values, units).to_dict(),
    }

    # Dominant pollutant from EPA when available, else max across available sub-indices
    dominant = indices["us_epa_2024"].get("dominant_pollutant")
    if not dominant:
        for key in ("india_cpcb", "punjab_peqs", "eea"):
            if indices[key].get("dominant_pollutant"):
                dominant = indices[key]["dominant_pollutant"]
                break

    return {
        "pollutants": rich,
        "indices": indices,
        "dominant_pollutant": dominant,
        "data_quality": data_quality,
        "calculated_at": datetime.now(UTC).isoformat(),
    }
