from radar.intelligence.discovery import discover
from radar.models import Mission

def test_new_mission_detected():
    mission = Mission(mission_id="abc", name="Quest")
    new, updated = discover([mission], {})
    assert [m.mission_id for m in new] == ["abc"]
    assert updated == []

def test_known_unchanged_mission_not_new():
    mission = Mission(mission_id="abc", name="Quest")
    new, updated = discover([mission], {"abc": {"name": "Quest", "notified": False}})
    assert new == []
    assert updated == []

def test_metadata_changes_do_not_trigger_update():
    mission = Mission(mission_id="abc", name="Quest v2", reward="500 Orbs")
    new, updated = discover([mission], {"abc": {"name": "Quest", "reward": "200 Orbs"}})
    assert new == []
    assert updated == []
