from __future__ import annotations

import logging
import re
import time
from urllib.parse import urlparse

import requests

from radar.models import Mission
from radar.notifications.templates import mission_embed

log = logging.getLogger(__name__)


def discord_webhook_validation_reason(value: str) -> str:
    """Return a safe, non-secret diagnostic for a Discord webhook URL."""
    if not isinstance(value, str):
        return "not_a_string"
    if not value:
        return "missing_or_empty"
    if value != value.strip():
        return "surrounding_whitespace"
    try:
        parsed = urlparse(value)
        port = parsed.port
    except ValueError:
        return "invalid_url_syntax"
    if parsed.scheme != "https":
        return "scheme_not_https"
    if parsed.hostname not in {"discord.com", "discordapp.com", "canary.discord.com", "ptb.discord.com"}:
        hostname = parsed.hostname or "missing"
        safe_hostname = re.sub(r"[^A-Za-z0-9.-]", "?", hostname)[:253]
        return f"host_not_discord_webhook_domain:{safe_hostname}"
    if port not in (None, 443):
        return "invalid_port"
    if parsed.username is not None or parsed.password is not None:
        return "userinfo_present"
    if parsed.fragment:
        return "fragment_present"
    if parsed.query not in ("", "wait=true"):
        return "unsupported_query"
    match = re.fullmatch(r"/api/webhooks/([^/]+)/([^/]+)", parsed.path)
    if not match:
        return "path_not_webhook_endpoint"
    webhook_id, token = match.groups()
    if not webhook_id.isdigit():
        return "webhook_id_not_numeric"
    if not re.fullmatch(r"[A-Za-z0-9._-]+", token):
        return "token_missing_or_unsupported_characters"
    return "valid"


def is_valid_discord_webhook_url(value: str) -> bool:
    """Accept only canonical HTTPS Discord webhook URLs, never arbitrary hosts."""
    return discord_webhook_validation_reason(value) == "valid"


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


def send_notification(
    webhook_url: str,
    mission: Mission,
    role_id: str,
    timeout: int = 20,
    max_rate_limit_retries: int = 3,
) -> bool:
    role_id = str(role_id).strip()
    if not is_valid_discord_webhook_url(webhook_url):
        log.error("Discord delivery blocked: webhook URL is not a valid Discord webhook URL")
        return False
    if not role_id.isdigit():
        log.error("Notifications enabled but missions role ID is invalid")
        return False

    payload = {
        "content": f"<@&{role_id}>\n**A NEW MISSION HAS EMERGED**",
        "embeds": [mission_embed(mission)],
        "allowed_mentions": {"parse": [], "roles": [role_id]},
    }
    for attempt in range(max_rate_limit_retries + 1):
        try:
            response = requests.post(webhook_url, json=payload, timeout=timeout, allow_redirects=False)
        except requests.RequestException as exc:
            # requests exception strings can contain the full request URL, including
            # the webhook token. Log only the exception class, never its message.
            log.error(
                "Discord delivery result is ambiguous for mission %s (%s); not retrying",
                mission.mission_id,
                type(exc).__name__,
            )
            return False
        if response.status_code in (200, 201, 204):
            return True
        if 300 <= response.status_code < 400:
            log.error(
                "Discord delivery blocked for mission %s: redirect response (%s) was not followed",
                mission.mission_id,
                response.status_code,
            )
            return False
        if response.status_code == 429:
            wait_seconds = _retry_after_seconds(response)
            if attempt >= max_rate_limit_retries or wait_seconds > 60:
                log.error(
                    "Discord rate limit could not be cleared for mission %s (retry_after=%.2fs)",
                    mission.mission_id, wait_seconds,
                )
                return False
            delay = wait_seconds + 0.25
            log.warning(
                "Discord rate limit for mission %s; waiting %.2fs (%d/%d)",
                mission.mission_id, delay, attempt + 1, max_rate_limit_retries,
            )
            time.sleep(delay)
            continue
        # Do not log response bodies: providers may echo request metadata.
        log.error("Discord webhook returned HTTP %s for mission %s", response.status_code, mission.mission_id)
        return False
    return False
