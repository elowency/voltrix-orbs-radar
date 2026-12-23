from radar.models import Mission
from radar.notifications.templates import mission_embed


def test_embed_has_premium_branding_hierarchy_and_actionable_link():
    mission = Mission(
        "123",
        "Royal Kingdom",
        mission_type="WATCH_VIDEO_ON_MOBILE",
        reward="200 Orbs",
        countries=["United States", "Canada"],
        availability="COUNTRY_RESTRICTED",
        url="https://discord.com/quests/123",
        starts_at="2026-12-22T00:00:00Z",
        expires_at="2026-12-28T00:00:00Z",
        verified=True,
    )
    embed = mission_embed(mission)

    assert embed["author"]["name"] == "VOLTRIX ORBS RADAR"
    assert embed["title"] == "Royal Kingdom"
    assert embed["url"] == mission.url
    assert embed["color"] == 0x168BFF
    assert embed["footer"]["text"] == "VOLTRIX MISSION INTELLIGENCE"
    assert "new mission" in embed["description"].lower()

    fields = {field["name"]: field["value"] for field in embed["fields"]}
    assert list(fields)[:4] == ["Available In", "Reward", "Platform", "Requirement"]
    assert fields["Available In"] == "United States, Canada"
    assert fields["Reward"] == "200 Orbs"
    assert fields["Platform"] == "Mobile"
    assert fields["Requirement"] == "Video"
    assert fields["Window"] == "<t:1797897600:d> → <t:1798416000:d>"
    assert fields["Open Mission"] == "[View on Discord](https://discord.com/quests/123)"
    assert "MULTI-REGION" not in str(embed)
    assert "Worldwide" not in str(embed)


def test_unknown_regions_are_omitted_instead_of_claimed_global_or_unverified():
    mission = Mission("1", "Unknown", reward="Not specified", url="https://discord.com/quests/1")
    embed = mission_embed(mission)
    fields = {field["name"]: field["value"] for field in embed["fields"]}

    assert "Region" not in fields
    assert "Available In" not in fields
    assert "Reward" not in fields
    assert fields["Open Mission"] == "[View on Discord](https://discord.com/quests/1)"
    assert "global" not in str(embed).lower()
    assert "multi-region" not in str(embed).lower()


def test_verified_global_is_labeled_explicitly_without_inventing_countries():
    mission = Mission(
        "2",
        "Global Quest",
        availability="GLOBAL",
        verified=True,
        countries=[],
        url="https://discord.com/quests/2",
    )
    fields = {field["name"]: field["value"] for field in mission_embed(mission)["fields"]}

    assert fields["Region"] == "Worldwide (verified)"
    assert "Available In" not in fields


def test_country_list_never_exceeds_discord_field_limit():
    mission = Mission(
        "1",
        "Large region",
        countries=[f"Country {index:03d} with long name" for index in range(100)],
        availability="COUNTRY_RESTRICTED",
        url="https://discord.com/quests/1",
    )
    fields = {field["name"]: field["value"] for field in mission_embed(mission)["fields"]}
    assert len(fields["Available In"]) <= 1024
    assert "more" in fields["Available In"]
