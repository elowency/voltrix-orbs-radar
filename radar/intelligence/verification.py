from urllib.parse import urlparse
from radar.models import Mission

def validate_mission(mission: Mission) -> list[str]:
    issues: list[str] = []
    if not mission.mission_id:
        issues.append("missing mission ID")
    if not mission.name:
        issues.append("missing mission name")
    if not mission.url:
        issues.append("missing direct mission URL")
    else:
        parsed = urlparse(mission.url)
        if parsed.scheme != "https" or parsed.hostname not in {"discord.com", "canary.discord.com"}:
            issues.append("mission URL is not an official Discord HTTPS URL")
        elif not parsed.path.startswith("/quests/"):
            issues.append("mission URL does not point to a Discord Quest")
    if mission.availability == "GLOBAL" and not mission.verified:
        issues.append("GLOBAL availability lacks verification")
    return issues
