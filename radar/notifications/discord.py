import logging
import time

import requests

from radar.models import Mission
from radar.notifications.templates import mission_embed

log = logging.getLogger(__name__)


def send_notification(
    webhook_url: str,
    mission: Mission,
    event: str = "NEW MISSION",
    timeout: int = 20,
    max_retries: int = 4,
) -> bool:
    if not webhook_url:
        log.info("Webhook not configured; notification skipped: %s", mission.name)
        return False

    payload = {"embeds": [mission_embed(mission, event)]}
    for attempt in range(max_retries + 1):
        try:
            response = requests.post(webhook_url, json=payload, timeout=timeout)
        except requests.RequestException as exc:
            log.warning("Discord webhook request failed for %s: %s", mission.name, exc)
            if attempt >= max_retries:
                return False
            time.sleep(min(2 ** attempt, 8))
            continue

        if response.status_code in (200, 204):
            return True

        if response.status_code == 429:
            try:
                retry_after = float(response.json().get("retry_after", 1))
            except (ValueError, TypeError, AttributeError):
                retry_after = 1.0
            retry_after = max(0.25, min(retry_after, 30.0))
            log.warning(
                "Discord rate limit for %s; retrying in %.2fs (attempt %d/%d)",
                mission.name, retry_after, attempt + 1, max_retries + 1,
            )
            if attempt >= max_retries:
                return False
            time.sleep(retry_after + 0.15)
            continue

        if response.status_code >= 500 and attempt < max_retries:
            delay = min(2 ** attempt, 8)
            log.warning("Discord returned HTTP %s; retrying in %ss", response.status_code, delay)
            time.sleep(delay)
            continue

        log.error("Discord webhook returned HTTP %s: %s", response.status_code, response.text[:300])
        return False

    return False
