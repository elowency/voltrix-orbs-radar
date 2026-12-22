from datetime import datetime, timezone

from radar.models import Mission


def _clean_types(value: str) -> str:
    parts = [part.strip().replace("_", " ").title() for part in value.split(",") if part.strip()]
    return " · ".join(parts) if parts else "Discord Quest"


def _format_date(value: str) -> str:
    if not value:
        return ""
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).strftime("%b %d, %Y · %H:%M UTC")
    except (TypeError, ValueError):
        return value[:80]


def mission_embed(mission: Mission, event: str = "NEW MISSION") -> dict:
    reward = mission.reward if mission.reward and mission.reward != "Not specified" else "Reward not listed"
    description = (
        f"**Reward**  {reward}\n"
        f"**Type**  {_clean_types(mission.mission_type)}"
    )

    fields = []
    if mission.availability and mission.availability != "UNKNOWN":
        fields.append({"name": "Availability", "value": mission.availability.replace("_", " ").title(), "inline": True})
    if mission.countries:
        fields.append({"name": "Eligible countries", "value": ", ".join(mission.countries)[:1024], "inline": False})
    if mission.age_restricted is True:
        fields.append({"name": "Age restriction", "value": "18+", "inline": True})

    starts = _format_date(mission.starts_at)
    expires = _format_date(mission.expires_at)
    if starts:
        fields.append({"name": "Starts", "value": starts, "inline": True})
    if expires:
        fields.append({"name": "Ends", "value": expires, "inline": True})

    embed = {
        "title": mission.name[:256],
        "description": description[:4096],
        "color": 0x168BFF,
        "fields": fields,
        "footer": {"text": f"VOLTRIX ORBS RADAR · {event} · Source: {mission.source}"},
    }
    if mission.url.startswith(("https://", "http://")):
        embed["url"] = mission.url
    return embed
