from __future__ import annotations
from datetime import datetime, timezone
from radar.models import Mission

def mission_to_dict(mission: Mission, notification_status: str, first_seen_at: str | None = None) -> dict:
    return {"name":mission.name,"mission_type":mission.mission_type,"reward":mission.reward,
        "countries":mission.countries,"availability":mission.availability,"url":mission.url,
        "starts_at":mission.starts_at,"expires_at":mission.expires_at,
        "age_restricted":mission.age_restricted,"source":mission.source,"verified":mission.verified,
        "notification_status":notification_status,
        "first_seen_at":first_seen_at or datetime.now(timezone.utc).isoformat()}
