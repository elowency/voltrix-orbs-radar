from __future__ import annotations

import logging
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

    # Do not mark missions as notified unless Discord confirms webhook delivery.
    for mission in new:
        sent = send_notification(settings.webhook_url, mission, "NEW MISSION", settings.timeout)
        if sent:
            state["missions"][mission.mission_id] = mission_to_dict(mission, notified=True)
        elif mission.mission_id not in state["missions"]:
            state["missions"][mission.mission_id] = mission_to_dict(mission, notified=False)

    for mission in updated:
        previous = state["missions"].get(mission.mission_id, {})
        sent = False
        if previous.get("notified"):
            sent = send_notification(settings.webhook_url, mission, "MISSION UPDATE", settings.timeout)
            # Keep the old fingerprint if delivery failed so the update is retried.
            if sent:
                state["missions"][mission.mission_id] = mission_to_dict(mission, notified=True)
        else:
            state["missions"][mission.mission_id] = mission_to_dict(mission, notified=False)

    # Previously discovered but not yet announced missions are retried once a webhook is configured.
    current_ids = {mission.mission_id for mission in accepted}
    for mission in accepted:
        previous = state["missions"].get(mission.mission_id, {})
        if not previous.get("notified") and mission not in new:
            sent = send_notification(settings.webhook_url, mission, "NEW MISSION", settings.timeout)
            if sent:
                state["missions"][mission.mission_id] = mission_to_dict(mission, notified=True)

    state["last_success"] = datetime.now(timezone.utc).isoformat()
    save_state(settings.state_path, state)
    log.info("Monitoring cycle completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
