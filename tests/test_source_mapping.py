from radar.models import Mission


def test_maps_documented_quest_and_region_payload():
    quest = {
        "id": "quest-123",
        "config": {
            "starts_at": "2026-12-01T00:00:00Z",
            "expires_at": "2027-01-01T00:00:00Z",
            "application": {"name": "Example Game"},
            "messages": {"quest_name": "Play Example Game"},
            "task_config_v2": {"tasks": [{"type": "PLAY_ON_DESKTOP"}]},
            "rewards_config": {"rewards": [{"orb_quantity": 250}]},
        },
    }
    regions = {
        "quest-123": {
            "id": "quest-123",
            "is_global": False,
            "regions": ["US", "GB"],
            "show_age_gate": True,
        }
    }
    mission = Mission.from_api(quest, regions)
    assert mission is not None
    assert mission.name == "Play Example Game"
    assert mission.countries == ["United States (US)", "United Kingdom (GB)"]
    assert mission.availability == "REGIONAL"
    assert mission.reward == "250 Orbs"
    assert mission.url == "https://discordquest.com/quests/quest-123"
    assert mission.age_restricted is True


def test_never_assumes_global_when_region_record_missing():
    quest = {"id": "quest-456", "config": {"application": {"name": "Game"}, "messages": {"quest_name": "Quest"}}}
    mission = Mission.from_api(quest, {})
    assert mission is not None
    assert mission.availability == "UNKNOWN"
