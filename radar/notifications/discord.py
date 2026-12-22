from __future__ import annotations
import logging
import time
import requests
from radar.models import Mission
from radar.notifications.templates import mission_embed

log = logging.getLogger(__name__)

def _retry_after_seconds(response: requests.Response) -> float:
    try:
        payload = response.json()
    except ValueError:
        payload = {}
    raw = payload.get("retry_after") if isinstance(payload, dict) else None
    if raw is None:
        raw = response.headers.get("Retry-After") or response.headers.get("X-RateLimit-Reset-After")
    try:
        return max(0.0, float(raw))
    except (TypeError, ValueError):
        return 2.0

def send_notification(webhook_url: str, mission: Mission, role_id: str,
                      timeout: int = 20, max_rate_limit_retries: int = 3) -> bool:
    role_id = str(role_id).strip()
    if not webhook_url:
        log.error("Notifications enabled but DISCORD_WEBHOOK_URL is missing")
        return False
    if not role_id.isdigit():
        log.error("Notifications enabled but UV role ID is invalid")
        return False
    payload = {
        "content": f"<@&{role_id}>\n**A NEW MISSION HAS EMERGED**",
        "embeds": [mission_embed(mission)],
        "allowed_mentions": {"parse": [], "roles": [role_id]},
    }
    for attempt in range(max_rate_limit_retries + 1):
        try:
            response = requests.post(webhook_url, json=payload, timeout=timeout)
        except requests.RequestException as exc:
            log.error("Discord delivery result is ambiguous for %s: %s", mission.mission_id, exc)
            return False
        if response.status_code in (200, 201, 204):
            return True
        if response.status_code == 429:
            wait_seconds = _retry_after_seconds(response)
            if attempt >= max_rate_limit_retries or wait_seconds > 60:
                log.error("Discord rate limit could not be cleared for %s (retry_after=%.2fs)", mission.mission_id, wait_seconds)
                return False
            delay = wait_seconds + 0.25
            log.warning("Discord rate limit for %s; waiting %.2fs (%d/%d)", mission.mission_id, delay, attempt + 1, max_rate_limit_retries)
            time.sleep(delay)
            continue
        log.error("Discord webhook returned HTTP %s: %s", response.status_code, response.text[:200])
        return False
    return False
