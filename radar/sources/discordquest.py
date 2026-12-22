from __future__ import annotations

import logging
import requests

from radar.models import Mission
from radar.sources.base import MissionSource

log = logging.getLogger(__name__)


class DiscordQuestSource(MissionSource):
    """Read-only adapter for DiscordQuest.com's documented public API.

    This adapter does not call Discord private endpoints and never uses user tokens.
    The provider is a third-party tracker, not Discord Inc.; source attribution is
    retained and the provider's current terms should be reviewed before public
    redistribution of its content.
    """

    name = "discordquest.com"

    def __init__(self, api_base: str, timeout: int = 20):
        self.api_base = api_base.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "VOLTRIX-ORBS-RADAR/1.0 (+https://github.com/elowency/voltrix-orbs-radar)",
            "Accept": "application/json",
        })

    def _get_json(self, endpoint: str):
        response = self.session.get(f"{self.api_base}/{endpoint}", timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def fetch(self) -> list[Mission]:
        quests_payload = self._get_json("quests")
        regions_payload = self._get_json("regions")

        if not isinstance(quests_payload, list):
            raise ValueError("Unexpected /quests response: expected a JSON array")
        region_entries = regions_payload.get("quests", []) if isinstance(regions_payload, dict) else []
        region_map = {
            str(entry.get("id")): entry
            for entry in region_entries
            if isinstance(entry, dict) and entry.get("id") is not None
        }

        missions = []
        for quest in quests_payload:
            mission = Mission.from_api(quest, region_map)
            if mission:
                missions.append(mission)
        log.info("Retrieved %d missions from %s", len(missions), self.name)
        return missions
