from __future__ import annotations
from datetime import datetime, timezone
from enum import Enum
from radar.models import Mission

class MissionWindow(str, Enum):
    ACTIVE = "active"
    UPCOMING = "upcoming"
    EXPIRED = "expired"
    UNVERIFIABLE = "unverifiable"

def parse_timestamp(value: str) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None

def mission_window(mission: Mission, now: datetime | None = None) -> MissionWindow:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    starts = parse_timestamp(mission.starts_at)
    expires = parse_timestamp(mission.expires_at)
    if starts is None or expires is None or expires <= starts:
        return MissionWindow.UNVERIFIABLE
    if now < starts:
        return MissionWindow.UPCOMING
    if now >= expires:
        return MissionWindow.EXPIRED
    return MissionWindow.ACTIVE
