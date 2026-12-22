from radar.intelligence.verification import validate_mission
from radar.models import Mission


def test_invalid_non_https_url():
    mission = Mission(mission_id="1", name="Test", url="http://example.com")
    assert "mission URL is not a valid HTTPS URL" in validate_mission(mission)


def test_unverified_global_is_flagged():
    mission = Mission(mission_id="1", name="Test", availability="GLOBAL", verified=False)
    assert "GLOBAL availability lacks verification" in validate_mission(mission)
