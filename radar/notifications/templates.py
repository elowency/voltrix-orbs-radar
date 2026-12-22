from radar.models import Mission


def mission_embed(mission: Mission, event: str = "NEW MISSION") -> dict:
    countries = ", ".join(mission.countries) if mission.countries else "Not verified"
    age_gate = "18+ age gate reported" if mission.age_restricted else (
        "Not reported" if mission.age_restricted is None else "No age gate reported"
    )
    fields = [
        {"name": "Mission Type", "value": mission.mission_type[:1024], "inline": True},
        {"name": "Reward", "value": mission.reward[:1024], "inline": True},
        {"name": "Availability", "value": mission.availability, "inline": True},
        {"name": "Available Countries", "value": countries[:1024], "inline": False},
        {"name": "Age Restriction", "value": age_gate, "inline": True},
        {"name": "Starts", "value": mission.starts_at or "Not specified", "inline": True},
        {"name": "Expires", "value": mission.expires_at or "Not specified", "inline": True},
        {"name": "Source", "value": mission.source, "inline": True},
    ]
    embed = {
        "title": f"{event}: {mission.name}"[:256],
        "description": "A Discord Quest has been detected by VOLTRIX ORBS RADAR.",
        "color": 0x168BFF,
        "fields": fields,
        "footer": {"text": "VOLTRIX ORBS RADAR · GLOBAL MONITORING SYSTEM"},
    }
    if mission.url.startswith("https://"):
        embed["url"] = mission.url
    return embed
