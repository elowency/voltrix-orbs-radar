from radar.intelligence.regional import classify_region
from radar.models import Mission

def test_unknown_without_country_data():
    mission = Mission(mission_id="1", name="Test")
    assert classify_region(mission) == "UNKNOWN"

def test_one_or_many_countries_use_same_explicit_label():
    one = Mission(mission_id="1", name="Test", countries=["United States"])
    many = Mission(mission_id="2", name="Test", countries=["United States", "Canada"])
    assert classify_region(one) == "COUNTRY_RESTRICTED"
    assert classify_region(many) == "COUNTRY_RESTRICTED"

def test_verified_global():
    mission = Mission(mission_id="1", name="Test", availability="GLOBAL", verified=True)
    assert classify_region(mission) == "GLOBAL"

def test_unverified_global_is_not_global():
    mission = Mission(mission_id="1", name="Test", availability="GLOBAL", verified=False)
    assert classify_region(mission) == "UNKNOWN"
