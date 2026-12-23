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


def test_untrusted_text_is_escaped_and_mentions_neutralized():
    mission = Mission(
        "99",
        "@everyone **FREE** [x](https://evil.test) <@123> `code`",
        mission_type="PLAY_ON_DESKTOP",
        reward="@here __spoiler__ https://bad.test <@&456> <@!789>",
        countries=["U<S>A", "Can@everyoneada", "<@999>"],
        availability="COUNTRY_RESTRICTED",
        url="https://discord.com/quests/99",
        verified=True,
    )
    embed = mission_embed(mission)
    text = str(embed)

    assert "@everyone" not in text
    assert "@here" not in text
    assert "<@123>" not in text
    assert "<@&456>" not in text
    assert "<@999>" not in text
    assert "<@!789>" not in text
    assert "\\*\\*FREE\\*\\*" in embed["title"]
    assert "\\[x\\]\\(https://evil.test\\)" in embed["title"]
    assert "\\`code\\`" in embed["title"]
    assert "@\u200beveryone" in embed["title"]
    assert "@\u200bhere" in {f["name"]: f["value"] for f in embed["fields"]}["Reward"]
    # Markdown link syntax is neutralized (escaped), not an active/clickable markdown link.
    assert "](https://evil.test)" not in embed["title"]
    assert "<\u200b@123\\>" in embed["title"]
    assert "<\u200b@&456\\>" in {f["name"]: f["value"] for f in embed["fields"]}["Reward"]
    assert "<\u200b@!789\\>" in {f["name"]: f["value"] for f in embed["fields"]}["Reward"]
    assert "<\u200b@999\\>" in {f["name"]: f["value"] for f in embed["fields"]}["Available In"]


def test_malicious_or_malformed_mission_name_falls_back_safely():
    mission = Mission("\n\t", "  \n\t  ", url="javascript:alert(1)")
    embed = mission_embed(mission)

    assert embed["title"] == "New mission"
    assert "url" not in embed
    fields = {field["name"]: field["value"] for field in embed["fields"]}
    assert "Open Mission" not in fields


def test_valid_mission_link_remains_functional_after_sanitization():
    mission = Mission("123", "Normal Name", reward="100 Orbs", url="https://discord.com/quests/123")
    embed = mission_embed(mission)
    fields = {field["name"]: field["value"] for field in embed["fields"]}

    assert embed["url"] == "https://discord.com/quests/123"
    assert fields["Open Mission"] == "[View on Discord](https://discord.com/quests/123)"


def test_long_reward_and_country_values_are_bounded():
    mission = Mission(
        "1",
        "Long",
        reward="R" * 5000,
        countries=[f"Country {i} " + ("X" * 60) for i in range(120)],
        availability="COUNTRY_RESTRICTED",
        url="https://discord.com/quests/1",
    )
    embed = mission_embed(mission)
    fields = {field["name"]: field["value"] for field in embed["fields"]}

    assert len(fields["Reward"]) <= 1024
    assert len(fields["Available In"]) <= 1024
    total = (
        len(embed["author"]["name"])
        + len(embed["title"])
        + len(embed["description"])
        + len(embed["footer"]["text"])
        + sum(len(f["name"]) + len(f["value"]) for f in embed["fields"])
    )
    assert total <= 6000


def test_extremely_long_mission_url_is_rejected_and_cta_omitted():
    long_url = "https://discord.com/quests/" + ("a" * 500)
    mission = Mission("1", "Quest", reward="100 Orbs", url=long_url)
    embed = mission_embed(mission)
    fields = {field["name"]: field["value"] for field in embed["fields"]}

    assert "url" not in embed
    assert "Open Mission" not in fields
    assert embed["title"] == "Quest"
    assert embed["author"]["name"] == "VOLTRIX ORBS RADAR"


def test_embed_size_overflow_is_always_enforced(monkeypatch):
    import radar.notifications.templates as templates

    monkeypatch.setattr(templates, "_TOTAL_LIMIT", 220)
    mission = Mission(
        "1",
        "A" * 300,
        mission_type="WATCH_VIDEO_ON_MOBILE",
        reward="R" * 5000,
        countries=[f"Country {i} " + ("X" * 60) for i in range(120)],
        availability="COUNTRY_RESTRICTED",
        url="https://discord.com/quests/1",
        starts_at="2026-12-22T00:00:00Z",
        expires_at="2026-12-28T00:00:00Z",
        verified=True,
    )
    embed = mission_embed(mission)

    total = (
        len(embed["author"]["name"])
        + len(embed["title"])
        + len(embed["description"])
        + len(embed["footer"]["text"])
        + sum(len(f["name"]) + len(f["value"]) for f in embed["fields"])
    )
    assert total <= 220
    # Design essentials remain present.
    assert embed["author"]["name"] == "VOLTRIX ORBS RADAR"
    assert embed["footer"]["text"] == "VOLTRIX MISSION INTELLIGENCE"
    assert embed["color"] == 0x168BFF
