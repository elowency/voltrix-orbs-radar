from datetime import timezone

from radar.intelligence.eligibility import parse_timestamp
from radar.models import Mission

PLATFORM_LABELS = {
    "DESKTOP": "Desktop",
    "MOBILE": "Mobile",
    "PLAYSTATION": "PlayStation",
    "XBOX": "Xbox",
    "BATTLE_NET": "Battle.net",
    "STEAM": "Steam",
    "EPIC": "Epic Games",
}


def _task_labels(mission_type: str) -> tuple[list[str], list[str]]:
    tokens = {part.strip().upper() for part in mission_type.split(",") if part.strip()}
    platforms: set[str] = set()
    activities: set[str] = set()
    for token in tokens:
        for key, label in PLATFORM_LABELS.items():
            if token.endswith(f"_ON_{key}") or token == key:
                platforms.add(label)
        if "WATCH_VIDEO" in token:
            activities.add("Video")
        elif "STREAM" in token:
            activities.add("Streaming")
        elif "PLAY" in token or "GAME" in token:
            activities.add("Gameplay")
        elif "ACTIVITY" in token or "ACHIEVEMENT" in token:
            activities.add("In-game activity")
    return sorted(platforms), sorted(activities)


def _discord_date(value: str) -> str:
    parsed = parse_timestamp(value)
    if parsed is None:
        return ""
    return f"<t:{int(parsed.astimezone(timezone.utc).timestamp())}:d>"


def _country_summary(countries: list[str]) -> str:
    unique = list(dict.fromkeys(country.strip() for country in countries if country.strip()))
    full = ", ".join(unique)
    if len(full) <= 1024:
        return full

    included: list[str] = []
    for country in unique:
        candidate = ", ".join(included + [country])
        remaining = len(unique) - len(included) - 1
        suffix = f" … +{remaining} more" if remaining else ""
        if len(candidate) + len(suffix) > 1024:
            break
        included.append(country)

    remaining = len(unique) - len(included)
    suffix = f" … +{remaining} more"
    base = ", ".join(included)
    if len(base) + len(suffix) > 1024:
        return f"{remaining} more countries"
    return base + suffix


def mission_embed(mission: Mission) -> dict:
    platforms, activities = _task_labels(mission.mission_type)
    fields: list[dict] = []

    if mission.reward and mission.reward not in {"Not specified", "Not listed by source"}:
        fields.append({"name": "Reward", "value": mission.reward[:1024], "inline": True})

    if mission.availability == "GLOBAL" and mission.verified:
        fields.append({"name": "Availability", "value": "Worldwide", "inline": True})
    elif mission.countries:
        fields.append({
            "name": "Available in",
            "value": _country_summary(mission.countries),
            "inline": False,
        })

    if platforms:
        fields.append({"name": "Platform", "value": " · ".join(platforms)[:1024], "inline": True})
    if activities:
        fields.append({"name": "Activity", "value": " · ".join(activities)[:1024], "inline": True})

    starts, expires = _discord_date(mission.starts_at), _discord_date(mission.expires_at)
    if starts and expires:
        fields.append({"name": "Duration", "value": f"{starts} – {expires}", "inline": True})
    if mission.age_restricted is True:
        fields.append({"name": "Age restriction", "value": "18+", "inline": True})

    return {
        "title": mission.name[:256],
        "url": mission.url,
        "description": "A new opportunity has entered the network.",
        "color": 0x168BFF,
        "fields": fields,
        "author": {"name": "✦ VOLTRIX MISSION INTELLIGENCE"},
        "footer": {"text": "VOLTRIX ORBS RADAR · NEW OPPORTUNITY DETECTED"},
    }
