def test_aqi_engine_import():
    from app.aqi_engine.service import calculate_all_standards

    result = calculate_all_standards({"pm25": 10})
    assert "indices" in result
