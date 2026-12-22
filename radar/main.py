from __future__ import annotations

import logging
import time
from datetime import datetime, timezone

from radar.intelligence.discovery import discover
from radar.intelligence.regional import classify_region
from radar.intelligence.verification import validate_mission
from radar.models import Mission
from radar.notifications.discord import send_notification
from radar.sources.discordquest import DiscordQuestSource
from radar.storage.database import load_state, save_state
from radar.storage.state import mission_to_dict
from radar.utils.config import load_settings
from radar.utils.logger import configure_logging

log = logging.getLogger("voltrix.radar")

# Keep each scheduled run comfortably below Discord webhook rate limits.
MAX_NOTIFICATIONS_PER_RUN = 50
NOTIFICATION_INTERVAL_SECONDS = 0.8


def main() -> int:
    settings = load_settings()
    configure_logging(settings.log_level)
    log.info("VOLTRIX ORBS RADAR starting")

    state = load_state(settings.state_path)
    source = DiscordQuestSource(settings.api_base, settings.timeout)
    try:
        missions = source.fetch()
    except Exception:
        log.exception("Source fetch failed; preserving previous state")
        return 1

    if not missions:
        log.warning("No missions returned; preserving previous state")
        return 0

    accepted: list[Mission] = []
    for mission in missions:
        mission.availability = classify_region(mission)
        issues = validate_mission(mission)
        if issues:
            log.warning("Skipping invalid mission %s: %s", mission.mission_id, ", ".join(issues))
            continue
        accepted.append(mission)

    new, updated = discover(accepted, state["missions"])
    log.info("Fetched %d missions; %d new; %d changed", len(accepted), len(new), len(updated))

    # Queue all discoveries durably, but only send a bounded number per run.
    # This prevents a first-run backlog from flooding Discord.
    notifications: dict[str, tuple[Mission, str]] = {}
    for mission in new:
        state["missions"][mission.mission_id] = mission_to_dict(mission, notified=False)
        notifications[mission.mission_id] = (mission, "NEW MISSION")

    for mission in updated:
        previous = state["missions"].get(mission.mission_id, {})
        event = "MISSION UPDATE" if previous.get("notified") else "NEW MISSION"
        notifications[mission.mission_id] = (mission, event)

    # Retry any previously discovered missions that have not been delivered.
    for mission in accepted:
        previous = state["missions"].get(mission.mission_id, {})
        if not previous.get("notified") and mission.mission_id not in notifications:
            notifications[mission.mission_id] = (mission, "NEW MISSION")

    pending = list(notifications.values())
    batch = pending[:MAX_NOTIFICATIONS_PER_RUN]
    log.info(
        "Notification queue: %d pending; sending up to %d this run",
        len(pending), len(batch),
    )

    delivered = 0
    for index, (mission, event) in enumerate(batch):
        if not send_notification(settings.webhook_url, mission, event, settings.timeout):
            log.warning(
                "Delivery paused at %d/%d; remaining alerts stay queued for the next run",
                delivered, len(pending),
            )
            break

        state["missions"][mission.mission_id] = mission_to_dict(mission, notified=True)
        delivered += 1
        if index < len(batch) - 1:
            time.sleep(NOTIFICATION_INTERVAL_SECONDS)

    # Ensure queued new missions remain in persistent state even if not sent yet.
    state["last_success"] = datetime.now(timezone.utc).isoformat()
    save_state(settings.state_path, state)
    log.info(
        "Monitoring cycle completed; delivered %d alerts; %d remain queued",
        delivered, max(0, len(pending) - delivered),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
