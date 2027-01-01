from radar.models import Mission
from radar.notifications.templates import mission_embed


def fields_for(mission):
    return {item["name"]: item["value"] for item in mission_embed(mission)["fields"]}


def test_original_voltrix_intelligence_layout_and_country_flags():
    mission = Mission(
        "123", "Royal Kingdom", mission_type="WATCH_VIDEO_ON_MOBILE",
        reward="200 Orbs", countries=["Canada", "United States"],
        availability="COUNTRY_RESTRICTED", country_codes=["CA", "US"],
        url="https://discord.com/quests/123",
        starts_at="2026-12-22T00:00:00Z", expires_at="2026-12-28T00:00:00Z",
        application_name="Royal Kingdom", application_id="545364944258990091",
        task_details=["WATCH_VIDEO_ON_MOBILE"], reward_sku_ids=["1287881739531976815"],
        verified=True,
    )
    embed = mission_embed(mission)
    fields = fields_for(mission)

    assert embed["author"]["name"] == "VOLTRIX ORBS RADAR  /  MISSION INTELLIGENCE"
    assert embed["title"] == "Royal Kingdom"
    assert embed["url"] == mission.url
    assert embed["color"] == 0x168BFF
    assert embed["footer"]["text"] == "VOLTRIX NETWORK  •  ORBS RADAR"
    assert fields["🌐  MISSION ORIGIN"] == "Unknown, not supplied by source"
    assert "Country restricted" in fields["📍  AVAILABILITY"]
    assert "🇨🇦 Canada" in fields["🗺️  ELIGIBLE COUNTRIES"]
    assert "🇺🇸 United States" in fields["🗺️  ELIGIBLE COUNTRIES"]
    assert "Watch video · Mobile" in fields["🎯  OBJECTIVES"]
    assert "200 Orbs" in fields["💎  REWARD"]
    assert "1287881739531976815" in fields["💎  REWARD"]
    assert fields["🔗  MISSION ACCESS"] == "[Open Discord Quest](https://discord.com/quests/123)"


def test_origin_is_never_inferred_from_available_countries():
    mission = Mission(
        "1", "Regional Quest", countries=["Spain"], country_codes=["ES"],
        availability="COUNTRY_RESTRICTED",
    )
    fields = fields_for(mission)
    assert fields["🌐  MISSION ORIGIN"] == "Unknown, not supplied by source"
    assert "🇪🇸 Spain" in fields["🗺️  ELIGIBLE COUNTRIES"]


def test_explicit_origin_and_application_metadata_are_displayed():
    mission = Mission(
        "2", "Campaign", origin_country="Spain",
        application_name="Publisher App", application_id="12345",
        feature_flags=["QUESTS_CDN"],
    )
    fields = fields_for(mission)
    assert fields["🌐  MISSION ORIGIN"] == "Spain"
    assert "Publisher App" in fields["🎮  CAMPAIGN / APPLICATION"]
    assert "12345" in fields["🎮  CAMPAIGN / APPLICATION"]
    assert "QUESTS_CDN" in fields["⚙️  FEATURES"]


def test_unknown_availability_is_explicit_not_assumed_global():
    fields = fields_for(Mission("3", "Unknown"))
    assert fields["📍  AVAILABILITY"] == "❔ Not provided by source"
    assert "Worldwide" not in str(fields)


def test_verified_global_is_labeled_explicitly():
    mission = Mission("4", "Global Quest", availability="GLOBAL", verified=True)
    assert fields_for(mission)["📍  AVAILABILITY"] == "🌐 Worldwide, verified by source"


def test_untrusted_text_is_escaped_and_mentions_neutralized():
    mission = Mission(
        "99", "@everyone **FREE** [x](https://evil.test) <@123>",
        reward="@here <@&456>", countries=["Can@everyoneada"],
        availability="COUNTRY_RESTRICTED", url="https://discord.com/quests/99",
    )
    embed = mission_embed(mission)
    text = str(embed)
    assert "@everyone" not in text
    assert "@here" not in text
    assert "<@123>" not in text
    assert "<@&456>" not in text
    assert "\\*\\*FREE\\*\\*" in embed["title"]


def test_invalid_mission_url_is_not_linked():
    embed = mission_embed(Mission("5", "Unsafe", url="javascript:alert(1)"))
    assert "url" not in embed
    assert "🔗  MISSION ACCESS" not in fields_for(Mission("5", "Unsafe", url="javascript:alert(1)"))


def test_long_values_respect_discord_embed_limits():
    mission = Mission(
        "6", "Long", reward="R" * 5000,
        countries=[f"Country {i} " + ("X" * 60) for i in range(120)],
        availability="COUNTRY_RESTRICTED",
        url="https://discord.com/quests/6",
    )
    embed = mission_embed(mission)
    assert len(embed["fields"]) <= 25
    assert all(len(item["name"]) <= 256 and len(item["value"]) <= 1024 for item in embed["fields"])
    total = len(embed["title"]) + len(embed["description"]) + len(embed["author"]["name"]) + len(embed["footer"]["text"])
    total += sum(len(item["name"]) + len(item["value"]) for item in embed["fields"])
    assert total <= 6000
