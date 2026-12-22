import logging
import requests
from radar.models import Mission
from radar.notifications.templates import mission_embed

log = logging.getLogger(__name__)


def send_notification(webhook_url: str, mission: Mission, event: str = "NEW MISSION", timeout: int = 20) -> bool:
    if not webhook_url:
        log.info("Webhook not configured; notification skipped: %s", mission.name)
        return False
    response = requests.post(
        webhook_url,
        json={"embeds": [mission_embed(mission, event)]},
        timeout=timeout,
    )
    if response.status_code not in (200, 204):
        log.error("Discord webhook returned HTTP %s: %s", response.status_code, response.text[:300])
        response.raise_for_status()
    return True
