from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterable

import pycountry


def _country_codes(values: Any) -> list[str]:
    if isinstance(values, dict):
        values = list(values.keys())
    if not isinstance(values, (list, tuple, set)):
        return []
    labels: dict[str, str] = {}
    for value in values:
        candidates: Iterable[Any] = (
            (value.get("country_code"), value.get("code"), value.get("country"), value.get("id"))
            if isinstance(value, dict) else (value,)
        )
        for candidate in candidates:
            code = str(candidate or "").strip().upper()
            if not re.fullmatch(r"[A-Z]{2}", code):
                continue
            country = pycountry.countries.get(alpha_2=code)
            if country:
                labels[code] = country.name
                break
    return [labels[code] for code in sorted(labels)]


def _explicit_country(value: Any) -> str:
    """Resolve only an explicit country value, never infer origin from availability."""
    if isinstance(value, dict):
        value = value.get("country_code") or value.get("code") or value.get("country") or value.get("name")
    raw = str(value or "").strip()
    if not raw:
        return ""
    code = raw.upper()
    if re.fullmatch(r"[A-Z]{2}", code):
        country = pycountry.countries.get(alpha_2=code)
        return country.name if country else ""
    try:
        country = pycountry.countries.lookup(raw)
        return country.name
    except LookupError:
        return ""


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
    application_name: str = ""
    application_id: str = ""
    country_codes: list[str] = field(default_factory=list)
    origin_country: str = ""
    task_details: list[str] = field(default_factory=list)
    reward_sku_ids: list[str] = field(default_factory=list)
    feature_flags: list[str] = field(default_factory=list)

    @classmethod
    def from_api(cls, quest: dict[str, Any], regions: dict[str, Any]) -> "Mission | None":
        if not isinstance(quest, dict):
            return None
        config = quest.get("config") if isinstance(quest.get("config"), dict) else quest
        quest_id = str(quest.get("id") or config.get("id") or "").strip()
        messages = config.get("messages") if isinstance(config.get("messages"), dict) else {}
        application = config.get("application") if isinstance(config.get("application"), dict) else {}
        name = str(
            messages.get("quest_name")
            or messages.get("game_title")
            or application.get("name")
            or ""
        ).strip()
        if not quest_id or not name:
            return None

        region_data = regions.get(quest_id, {})
        if not isinstance(region_data, dict):
            region_data = {}
        is_global = region_data.get("is_global") is True
        raw_regions = region_data.get("regions", [])
        countries = _country_codes(raw_regions)
        country_codes = []
        if isinstance(raw_regions, (list, tuple, set)):
            for item in raw_regions:
                candidates = (item.get("country_code"), item.get("code"), item.get("country"), item.get("id")) if isinstance(item, dict) else (item,)
                for candidate in candidates:
                    code = str(candidate or "").strip().upper()
                    if re.fullmatch(r"[A-Z]{2}", code) and pycountry.countries.get(alpha_2=code):
                        country_codes.append(code)
                        break
        country_codes = sorted(set(country_codes))

        tasks_cfg = config.get("task_config_v2") or config.get("task_config") or {}
        tasks = tasks_cfg.get("tasks", []) if isinstance(tasks_cfg, dict) else []
        task_types: list[str] = []
        if isinstance(tasks, list):
            for task in tasks:
                if isinstance(task, dict):
                    task_type = task.get("type") or task.get("task_type")
                    if task_type:
                        task_types.append(str(task_type))
        elif isinstance(tasks, dict):
            task_types.extend(str(key) for key in tasks.keys())
        task_types = sorted(set(task_types))
        mission_type = ", ".join(task_types) or "Discord Quest"

        reward_parts: list[str] = []
        reward_sku_ids: list[str] = []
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
                sku = reward.get("sku_id") or reward.get("sku") or reward.get("skuId")
                if sku is not None:
                    reward_sku_ids.append(str(sku))
        reward = ", ".join(dict.fromkeys(reward_parts)) or "Not specified"
        availability = "GLOBAL" if is_global else ("COUNTRY_RESTRICTED" if countries else "UNKNOWN")
        age_gate = region_data.get("show_age_gate")

        origin_value = (
            config.get("country_of_origin")
            or config.get("origin_country")
            or config.get("country_code")
            or application.get("country_code")
        )
        feature_values = config.get("features") or config.get("feature_flags") or []
        if isinstance(feature_values, dict):
            feature_values = list(feature_values.keys())
        feature_flags = [str(item) for item in feature_values if isinstance(item, (str, int))] if isinstance(feature_values, (list, tuple, set)) else []

        return cls(
            mission_id=quest_id,
            name=name,
            mission_type=mission_type,
            reward=reward,
            countries=countries,
            availability=availability,
            url=f"https://discord.com/quests/{quest_id}",
            starts_at=str(config.get("starts_at") or ""),
            expires_at=str(config.get("expires_at") or ""),
            age_restricted=age_gate if isinstance(age_gate, bool) else None,
            source="discordquest.com",
            verified=bool(is_global or countries),
            raw=quest,
            application_name=str(application.get("name") or ""),
            application_id=str(application.get("id") or config.get("application_id") or ""),
            country_codes=country_codes,
            origin_country=_explicit_country(origin_value),
            task_details=task_types,
            reward_sku_ids=sorted(set(reward_sku_ids)),
            feature_flags=feature_flags,
        )
