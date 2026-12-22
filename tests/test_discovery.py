from radar.intelligence.discovery import discover
from radar.models import Mission


def test_new_mission_detected():
    mission = Mission(mission_id="abc", name="Quest")
    new, updated = discover([mission], {})
    assert [m.mission_id for m in new] == ["abc"]
    assert updated == []


def test_known_unchanged_mission_not_new():
    mission = Mission(mission_id="abc", name="Quest")
    known = {"abc": {
        "name": "Quest", "mission_type": "Unknown", "reward": "Not specified",
        "countries": [], "availability": "UNKNOWN", "url": "", "expires_at": "",
    }}
    new, updated = discover([mission], known)
    assert new == []
    assert updated == []
