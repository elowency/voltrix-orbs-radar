from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pycountry


def country_label(code: str) -> str:
    normalized = str(code).strip().upper()
    country = pycountry.countries.get(alpha_2=normalized)
    return f"{country.name} ({normalized})" if country else normalized


@dataclass
class Mission:
    mission_id: str
    name: str
    mission_type: str = "Unknown"
    reward: str = "Not specified"
    countries: list[str] = field(default_factory=list)
    availability: str = "UNKNOWN"
    url: str = ""
    starts_at: str = ""
    expires_at: str = ""
    age_restricted: bool | None = None
    source: str = "discordquest.com"
    verified: bool = False
    raw: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_api(cls, quest: dict[str, Any], regions: dict[str, Any]) -> "Mission | None":
        if not isinstance(quest, dict):
            return None
        config = quest.get("config") if isinstance(quest.get("config"), dict) else quest
        quest_id = str(quest.get("id") or config.get("id") or "").strip()
        messages = config.get("messages") if isinstance(config.get("messages"), dict) else {}
        application = config.get("application") if isinstance(config.get("application"), dict) else {}
        name = str(messages.get("quest_name") or messages.get("game_title") or application.get("name") or "").strip()
        if not quest_id or not name:
            return None

        region_data = regions.get(quest_id, {})
        is_global = region_data.get("is_global") is True
        country_codes = region_data.get("regions") or []
        countries = [country_label(str(code)) for code in country_codes if str(code).strip()]

        tasks_cfg = config.get("task_config_v2") or config.get("task_config") or {}
        tasks = tasks_cfg.get("tasks", []) if isinstance(tasks_cfg, dict) else []
        task_types = []
        if isinstance(tasks, list):
            for task in tasks:
                if isinstance(task, dict):
                    task_types.append(str(task.get("type") or task.get("task_type") or ""))
        elif isinstance(tasks, dict):
            task_types.extend(str(key) for key in tasks.keys())
        mission_type = ", ".join(sorted({t for t in task_types if t})) or "Discord Quest"

        reward_parts = []
        rewards_cfg = config.get("rewards_config") or {}
        rewards = rewards_cfg.get("rewards", []) if isinstance(rewards_cfg, dict) else []
        if isinstance(rewards, list):
            for reward in rewards:
                if not isinstance(reward, dict):
                    continue
                if reward.get("orb_quantity"):
                    reward_parts.append(f'{reward["orb_quantity"]} Orbs')
                elif isinstance(reward.get("messages"), dict) and reward["messages"].get("name"):
                    reward_parts.append(str(reward["messages"]["name"]))
                elif reward.get("type") is not None:
                    reward_parts.append(f'Reward type {reward["type"]}')
        reward = ", ".join(dict.fromkeys(reward_parts)) or "Not specified"

        availability = "GLOBAL" if is_global else ("REGIONAL" if countries else "UNKNOWN")
        return cls(
            mission_id=quest_id,
            name=name,
            mission_type=mission_type,
            reward=reward,
            countries=countries,
            availability=availability,
            url=str(quest.get("url") or config.get("url") or messages.get("quest_url") or "").strip(),
            starts_at=str(config.get("starts_at") or ""),
            expires_at=str(config.get("expires_at") or ""),
            age_restricted=region_data.get("show_age_gate") if isinstance(region_data.get("show_age_gate"), bool) else None,
            source="discordquest.com",
            verified=bool(is_global or countries),
            raw=quest,
        )
