from radar.intelligence.verification import validate_mission
from radar.models import Mission

def test_invalid_non_https_url():
    mission = Mission(mission_id="1", name="Test", url="http://discord.com/quests/1")
    assert "mission URL is not an official Discord HTTPS URL" in validate_mission(mission)

def test_missing_direct_link_is_rejected():
    mission = Mission(mission_id="1", name="Test")
    assert "missing direct mission URL" in validate_mission(mission)

def test_official_link_is_accepted():
    mission = Mission(mission_id="1", name="Test", url="https://discord.com/quests/1")
    assert validate_mission(mission) == []
