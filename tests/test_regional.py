from radar.intelligence.regional import classify_region
from radar.models import Mission


def test_unknown_without_country_data():
    mission = Mission(mission_id="1", name="Test")
    assert classify_region(mission) == "UNKNOWN"


def test_country_data_is_regional():
    mission = Mission(mission_id="1", name="Test", countries=["US"])
    assert classify_region(mission) == "REGIONAL"


def test_verified_global():
    mission = Mission(mission_id="1", name="Test", availability="GLOBAL", verified=True)
    assert classify_region(mission) == "GLOBAL"
