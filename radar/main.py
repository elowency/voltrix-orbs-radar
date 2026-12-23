from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from radar.intelligence.eligibility import MissionWindow, mission_window, parse_timestamp
from radar.intelligence.regional import classify_region
from radar.intelligence.verification import validate_mission
from radar.models import Mission
from radar.notifications.discord import discord_webhook_validation_reason, is_valid_discord_webhook_url, send_notification
from radar.sources.discordquest import DiscordQuestSource
from radar.storage.database import load_state, save_state
from radar.storage.state import mission_to_dict
from radar.utils.config import load_settings
from radar.utils.logger import configure_logging

log = logging.getLogger("voltrix.radar")
MAX_NOTIFICATIONS_PER_RUN = 20
NOTIFICATION_INTERVAL_SECONDS = 1.2
PENDING_DELIVERY_TTL = timedelta(minutes=30)
START_NOTIFICATION_GRACE = timedelta(minutes=45)


def _initial_status(mission: Mission, now: datetime, notifications_enabled: bool) -> str:
    window = mission_window(mission, now)
    if window == MissionWindow.EXPIRED:
        return "suppressed_expired"
    if window == MissionWindow.UNVERIFIABLE:
        return "suppressed_unverifiable"
    if not notifications_enabled:
        return "suppressed_notifications_disabled"
    if window == MissionWindow.UPCOMING:
        return "pending_start"
    return "pending_delivery"


def process_cycle(
    missions: list[Mission],
    state: dict,
    state_path: Path,
    *,
    notifications_enabled: bool,
    webhook_url: str,
    role_id: str,
    now: datetime | None = None,
    sender: Callable[..., bool] | None = None,
    max_notifications_per_run: int = 5,
) -> dict[str, int]:
    """Migrate legacy state and deliver only unseen active mission IDs once."""
    # Fail closed before mutating state: a missing or malformed webhook must not
    # consume new mission IDs as failed delivery attempts.
    if notifications_enabled:
        if not is_valid_discord_webhook_url(webhook_url):
            raise ValueError("Notifications are enabled, but DISCORD_WEBHOOK_URL is not a valid Discord webhook URL")
        if not str(role_id).strip().isdigit():
            raise ValueError("Notifications are enabled, but RADAR_MISSIONS_ROLE_ID is invalid")

    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    sender = sender or send_notification
    known: dict = state.setdefault("missions", {})
    stats = {"new": 0, "queued": 0, "sent": 0, "failed": 0, "suppressed": 0, "baseline": 0}

    if not state.get("initialized") and not known:
        for mission in missions:
            mission.availability = classify_region(mission)
            if validate_mission(mission):
                continue
            known[mission.mission_id] = mission_to_dict(mission, "baseline", now.isoformat())
        state.update({"schema_version": 2, "initialized": True, "last_success": now.isoformat()})
        save_state(state_path, state)
        stats["baseline"] = len(known)
        log.info("Initial baseline stored: %d missions; no notifications sent", len(known))
        return stats

    # Migrate all old IDs as already seen; never replay legacy notified=false entries.
    if not state.get("initialized"):
        for entry in known.values():
            if isinstance(entry, dict):
                entry.pop("notified", None)
                entry.setdefault("notification_status", "legacy_seen")
        state["initialized"] = True
        state["schema_version"] = 2
        log.info("Migrated %d legacy mission IDs as already seen", len(known))

    current = {m.mission_id: m for m in missions if m.mission_id}
    for mission in current.values():
        mission.availability = classify_region(mission)
        issues = validate_mission(mission)
        if issues:
            log.warning("Skipping invalid mission %s: %s", mission.mission_id, ", ".join(issues))
            continue
        if mission.mission_id in known:
            continue
        status = _initial_status(mission, now, notifications_enabled)
        known[mission.mission_id] = mission_to_dict(mission, status, now.isoformat())
        stats["new"] += 1
        if status == "pending_delivery":
            stats["queued"] += 1
        elif status.startswith("suppressed_"):
            stats["suppressed"] += 1

    eligible: list[Mission] = []
    for mission_id, entry in list(known.items()):
        if not isinstance(entry, dict):
            continue
        status = entry.get("notification_status", "legacy_seen")
        mission = current.get(mission_id)
        if status in {"pending_delivery", "pending_start"} and not notifications_enabled:
            entry["notification_status"] = "suppressed_notifications_disabled"
            stats["suppressed"] += 1
            continue
        if status == "pending_start":
            if mission is None:
                continue
            window = mission_window(mission, now)
            starts = parse_timestamp(mission.starts_at)
            if window == MissionWindow.EXPIRED:
                entry["notification_status"] = "suppressed_expired"
            elif window == MissionWindow.UNVERIFIABLE:
                entry["notification_status"] = "suppressed_unverifiable"
            elif window == MissionWindow.ACTIVE and starts and now - starts <= START_NOTIFICATION_GRACE:
                entry["notification_status"] = "pending_delivery"
                entry["first_seen_at"] = now.isoformat()
            elif window == MissionWindow.ACTIVE:
                entry["notification_status"] = "suppressed_stale"
            status = entry.get("notification_status", status)
            if status != "pending_delivery":
                continue
        if status != "pending_delivery":
            continue
        if mission is None:
            entry["notification_status"] = "suppressed_unavailable"
            continue
        window = mission_window(mission, now)
        first_seen = parse_timestamp(entry.get("first_seen_at", ""))
        if window == MissionWindow.EXPIRED:
            entry["notification_status"] = "suppressed_expired"
        elif window == MissionWindow.UNVERIFIABLE:
            entry["notification_status"] = "suppressed_unverifiable"
        elif window == MissionWindow.UPCOMING:
            entry["notification_status"] = "pending_start"
        elif first_seen is None or now - first_seen > PENDING_DELIVERY_TTL:
            entry["notification_status"] = "suppressed_stale"
        else:
            eligible.append(mission)

    eligible.sort(key=lambda item: known[item.mission_id].get("first_seen_at", ""))
    batch_limit = max(1, min(MAX_NOTIFICATIONS_PER_RUN, int(max_notifications_per_run)))
    batch = eligible[:batch_limit]
    stats["queued"] = max(stats["queued"], len(eligible))
    state["last_success"] = now.isoformat()
    save_state(state_path, state)

    for index, mission in enumerate(batch):
        entry = known[mission.mission_id]
        entry["notification_status"] = "attempted"
        entry["attempted_at"] = now.isoformat()
        save_state(state_path, state)
        try:
            delivered = sender(webhook_url, mission, role_id)
        except Exception:
            log.exception("Unexpected delivery error for mission %s", mission.mission_id)
            delivered = False
        entry["notification_status"] = "sent" if delivered else "delivery_failed"
        entry["delivered_at"] = datetime.now(timezone.utc).isoformat() if delivered else None
        save_state(state_path, state)
        stats["sent" if delivered else "failed"] += 1
        if index < len(batch) - 1:
            import time
            time.sleep(NOTIFICATION_INTERVAL_SECONDS)

    log.info(
        "Cycle complete: new=%d sent=%d failed=%d suppressed=%d queued=%d",
        stats["new"], stats["sent"], stats["failed"], stats["suppressed"],
        max(0, len(eligible) - len(batch)),
    )
    return stats


def main() -> int:
    settings = load_settings()
    configure_logging(settings.log_level)
    log.info("VOLTRIX ORBS RADAR starting; notifications_enabled=%s", settings.notifications_enabled)

    if settings.notifications_enabled:
        if not is_valid_discord_webhook_url(settings.webhook_url):
            reason = discord_webhook_validation_reason(settings.webhook_url)
            log.error("Delivery blocked: Discord webhook validation failed (%s)", reason)
            return 2
        if not settings.missions_role_id.isdigit():
            log.error("Delivery blocked: RADAR_MISSIONS_ROLE_ID must contain only digits")
            return 2

    state = load_state(settings.state_path)
    source = DiscordQuestSource(settings.api_base, settings.timeout)
    try:
        missions = source.fetch()
    except Exception:
        log.exception("Source fetch failed; preserving previous state")
        return 1
    if not missions:
        log.error("Source returned zero missions; preserving previous state")
        return 1
    process_cycle(
        missions,
        state,
        settings.state_path,
        notifications_enabled=settings.notifications_enabled,
        webhook_url=settings.webhook_url,
        role_id=settings.missions_role_id,
        max_notifications_per_run=settings.max_notifications_per_run,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
