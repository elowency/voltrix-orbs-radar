from radar.models import Mission

def test_maps_documented_quest_and_only_valid_country_codes():
    quest = {"id": "quest-123", "config": {
        "starts_at": "2026-12-01T00:00:00Z", "expires_at": "2027-01-01T00:00:00Z",
        "application": {"name": "Example Game"}, "messages": {"quest_name": "Play Example Game"},
        "task_config_v2": {"tasks": [{"type": "PLAY_ON_DESKTOP"}]},
        "rewards_config": {"rewards": [{"orb_quantity": 250}]}}}
    regions = {"quest-123": {"id": "quest-123", "is_global": False,
        "regions": ["US", "GB", "INCLUDE", "EXCLUDE", "ZZ"], "show_age_gate": True}}
    mission = Mission.from_api(quest, regions)
    assert mission is not None
    assert mission.name == "Play Example Game"
    assert mission.countries == ["United Kingdom", "United States"]
    assert mission.availability == "COUNTRY_RESTRICTED"
    assert mission.reward == "250 Orbs"
    assert mission.url == "https://discord.com/quests/quest-123"
    assert mission.age_restricted is True

def test_never_assumes_global_when_region_record_missing():
    quest = {"id": "quest-456", "config": {"application": {"name": "Game"}, "messages": {"quest_name": "Quest"}}}
    mission = Mission.from_api(quest, {})
    assert mission is not None
    assert mission.availability == "UNKNOWN"
    assert mission.countries == []

def test_region_dict_entries_can_contain_country_codes():
    quest = {"id": "q", "config": {"application": {"name": "Game"}, "messages": {"quest_name": "Quest"}}}
    mission = Mission.from_api(quest, {"q": {"regions": [{"country_code": "CA"}, {"code": "US"}]}})
    assert mission is not None
    assert mission.countries == ["Canada", "United States"]


def test_maps_application_reward_and_explicit_campaign_origin_metadata():
    quest = {"id": "q-extra", "config": {
        "country_of_origin": "ES",
        "application": {"id": "545364944258990091", "name": "Publisher App"},
        "messages": {"quest_name": "Campaign Quest"},
        "task_config_v2": {"tasks": [{"type": "WATCH_VIDEO"}, {"type": "WATCH_VIDEO_ON_MOBILE"}]},
        "rewards_config": {"rewards": [{"orb_quantity": 200, "sku_id": "1287881739531976815"}]},
        "features": ["QUESTS_CDN"],
    }}
    mission = Mission.from_api(quest, {})
    assert mission is not None
    assert mission.origin_country == "Spain"
    assert mission.application_name == "Publisher App"
    assert mission.application_id == "545364944258990091"
    assert mission.task_details == ["WATCH_VIDEO", "WATCH_VIDEO_ON_MOBILE"]
    assert mission.reward_sku_ids == ["1287881739531976815"]
    assert mission.feature_flags == ["QUESTS_CDN"]


def test_available_region_does_not_become_campaign_origin():
    quest = {"id": "q-region", "config": {
        "application": {"name": "Campaign"}, "messages": {"quest_name": "Regional Quest"}}}
    mission = Mission.from_api(quest, {"q-region": {"is_global": False, "regions": ["ES"]}})
    assert mission is not None
    assert mission.countries == ["Spain"]
    assert mission.origin_country == ""
