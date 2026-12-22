from datetime import datetime, timezone
from radar.intelligence.eligibility import MissionWindow, mission_window
from radar.models import Mission

NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)

def test_active_window_is_inclusive_at_start_and_exclusive_at_expiry():
    mission = Mission("1", "Active", starts_at="2026-12-22T12:00:00Z", expires_at="2026-12-23T12:00:00Z")
    assert mission_window(mission, NOW) == MissionWindow.ACTIVE

def test_expired_mission_is_rejected():
    mission = Mission("1", "Expired", starts_at="2026-12-20T12:00:00Z", expires_at="2026-12-22T11:59:59Z")
    assert mission_window(mission, NOW) == MissionWindow.EXPIRED

def test_future_mission_is_not_active_yet():
    mission = Mission("1", "Future", starts_at="2026-12-22T12:00:01Z", expires_at="2026-12-23T12:00:00Z")
    assert mission_window(mission, NOW) == MissionWindow.UPCOMING

def test_missing_or_invalid_dates_are_unverifiable():
    assert mission_window(Mission("1", "No dates"), NOW) == MissionWindow.UNVERIFIABLE
    invalid = Mission("2", "Bad interval", starts_at="2026-12-23T00:00:00Z", expires_at="2026-12-22T00:00:00Z")
    assert mission_window(invalid, NOW) == MissionWindow.UNVERIFIABLE
