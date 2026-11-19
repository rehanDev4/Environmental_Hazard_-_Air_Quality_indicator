from app.aqi_engine.service import calculate_all_standards
from app.aqi_engine import us_epa_2024, eea, punjab_peqs, india_cpcb


def test_lahore_pm25_112_cross_standard():
    """Regression: Lahore example 112 µg/m³ PM2.5 across standards."""
    result = calculate_all_standards({"pm25": {"value": 112, "unit": "ug/m3"}}, data_quality="demo")
    assert result["pollutants"]["pm25"]["value"] == 112
    assert result["dominant_pollutant"] == "pm25"

    epa = result["indices"]["us_epa_2024"]
    assert epa["value"] is not None
    # 112 falls in 55.5-125.4 → AQI 151-200 (Unhealthy)
    assert 151 <= epa["value"] <= 200
    assert epa["category"] == "Unhealthy"

    eea_i = result["indices"]["eea"]
    assert eea_i["category"] in {"Poor", "Very Poor", "Extremely Poor"}

    peqs = result["indices"]["punjab_peqs"]
    assert peqs["value"] is not None
    assert peqs["metadata"]["statutory_peqs_index"] == round((112 / 35) * 100, 1)

    cpcb = result["indices"]["india_cpcb"]
    # 112 in 91-120 → 201-300 Poor
    assert 201 <= cpcb["value"] <= 300
    assert cpcb["category"] == "Poor"


def test_epa_pm25_boundaries():
    assert us_epa_2024.calculate({"pm25": 9.0}).category == "Good"
    assert us_epa_2024.calculate({"pm25": 9.1}).category == "Moderate"
    assert us_epa_2024.calculate({"pm25": 35.4}).category == "Moderate"
    assert us_epa_2024.calculate({"pm25": 35.5}).category == "Unhealthy for Sensitive Groups"


def test_missing_pollutants():
    empty = calculate_all_standards({})
    for key in empty["indices"].values():
        assert key["value"] is None


def test_eea_incomplete_coverage_limitation():
    result = eea.calculate({"pm25": 15})
    assert any("Incomplete" in lim for lim in result.limitations)
    assert result.category == "Fair"


def test_peqs_ratio():
    result = punjab_peqs.calculate({"pm25": 35})
    assert result.sub_indices["pm25"] == 100.0


def test_cpcb_rounding_between_breakpoints():
    mid = india_cpcb.calculate({"pm25": 45})
    assert mid.value is not None
    assert mid.category == "Satisfactory"


def test_dominant_pollutant_selection():
    result = us_epa_2024.calculate({"pm25": 12, "pm10": 300})
    assert result.dominant_pollutant == "pm10"
