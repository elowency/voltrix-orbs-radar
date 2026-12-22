from radar.models import Mission
from radar.notifications.templates import mission_embed

def test_embed_has_branding_linked_title_countries_platform_and_duration():
    mission = Mission("123", "Royal Kingdom", mission_type="WATCH_VIDEO_ON_MOBILE",
        reward="200 Orbs", countries=["United States", "Canada"], availability="COUNTRY_RESTRICTED",
        url="https://discord.com/quests/123", starts_at="2026-12-22T00:00:00Z",
        expires_at="2026-12-28T00:00:00Z", verified=True)
    embed = mission_embed(mission)
    assert embed["title"] == "Royal Kingdom"
    assert embed["url"] == mission.url
    assert "VOLTRIX MISSION INTELLIGENCE" in embed["author"]["name"]
    fields = {f["name"]: f["value"] for f in embed["fields"]}
    assert fields["Available in"] == "United States, Canada"
    assert fields["Platform"] == "Mobile"
    assert fields["Activity"] == "Video"
    assert "<t:" in fields["Duration"]
    assert "MULTI-REGION" not in str(embed)

def test_unknown_regions_are_not_claimed_global():
    mission = Mission("1", "Unknown", url="https://discord.com/quests/1")
    fields = {f["name"]: f["value"] for f in mission_embed(mission)["fields"]}
    assert fields["Availability"] == "Not verified by source"
