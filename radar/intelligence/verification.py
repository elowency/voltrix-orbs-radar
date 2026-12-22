from radar.models import Mission
from urllib.parse import urlparse


def validate_mission(mission: Mission) -> list[str]:
    issues = []
    if not mission.mission_id:
        issues.append("missing mission ID")
    if not mission.name:
        issues.append("missing mission name")
    if mission.url:
        parsed = urlparse(mission.url)
        if parsed.scheme != "https" or not parsed.netloc:
            issues.append("mission URL is not a valid HTTPS URL")
    if mission.availability == "GLOBAL" and not mission.verified:
        issues.append("GLOBAL availability lacks verification")
    return issues
