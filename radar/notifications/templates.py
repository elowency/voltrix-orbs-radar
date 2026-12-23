import re
from datetime import timezone
from urllib.parse import urlparse

from radar.intelligence.eligibility import parse_timestamp
from radar.models import Mission

PLATFORM_LABELS = {
    "DESKTOP": "Desktop",
    "MOBILE": "Mobile",
    "PLAYSTATION": "PlayStation",
    "XBOX": "Xbox",
    "BATTLE_NET": "Battle.net",
    "STEAM": "Steam",
    "EPIC": "Epic Games",
}

BRAND_COLOR = 0x168BFF
BRAND_AUTHOR = "VOLTRIX ORBS RADAR"
BRAND_FOOTER = "VOLTRIX MISSION INTELLIGENCE"

# Discord embed limits (conservative/safe)
_TITLE_LIMIT = 256
_FIELD_NAME_LIMIT = 256
_FIELD_VALUE_LIMIT = 1024
_DESCRIPTION_LIMIT = 4096
_FOOTER_LIMIT = 2048
_AUTHOR_LIMIT = 256
_TOTAL_LIMIT = 6000
# Mission URLs are expected to be short official quest links; enforce a strict cap.
_URL_MAX_LENGTH = 200
_MARKDOWN_ESCAPE_RE = re.compile(r"([\\`*_~|>\[\]\(\)])")
# Neutralize mass mentions even when embedded inside a larger token.
_MENTION_RE = re.compile(r"@(everyone|here)", re.IGNORECASE)
# Neutralize Discord mention/channel tokens like <@123>, <@!123>, <@&123>, <#123>.
_ANGLE_MENTION_RE = re.compile(r"<(@[!&]?\d+|#\d+)>")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

def _task_labels(mission_type: str) -> tuple[list[str], list[str]]:
    tokens = {part.strip().upper() for part in mission_type.split(",") if part.strip()}
    platforms: set[str] = set()
    activities: set[str] = set()
    for token in tokens:
        for key, label in PLATFORM_LABELS.items():
            if token.endswith(f"_ON_{key}") or token == key:
                platforms.add(label)
        if "WATCH_VIDEO" in token:
            activities.add("Video")
        elif "STREAM" in token:
            activities.add("Streaming")
        elif "PLAY" in token or "GAME" in token:
            activities.add("Gameplay")
        elif "ACTIVITY" in token or "ACHIEVEMENT" in token:
            activities.add("In-game activity")
    return sorted(platforms), sorted(activities)


def _sanitize_text(value: object, *, limit: int) -> str:
    """Escape untrusted text for Discord while preserving readable content."""
    if not isinstance(value, str):
        return ""
    text = _CONTROL_RE.sub("", value).replace("\r", " ").replace("\n", " ").strip()
    if not text:
        return ""
    # Preserve safe Discord timestamp tokens; escape everything else.
    placeholders: dict[str, str] = {}

    def _keep_timestamp(match: re.Match[str]) -> str:
        key = f"TSPLACEHOLDER{len(placeholders)}ENDTS"
        placeholders[key] = match.group(0)
        return key

    text = re.sub(r"<t:\d+:[A-Za-z]>", _keep_timestamp, text)
    zwsp = chr(0x200B)
    # Neutralize mentions before markdown escaping so tokens are fully broken.
    text = _ANGLE_MENTION_RE.sub(lambda match: "<" + zwsp + match.group(1) + ">", text)
    text = _MENTION_RE.sub(lambda m: "@" + zwsp + m.group(1), text)
    text = _MARKDOWN_ESCAPE_RE.sub(lambda m: "\\" + m.group(1), text)
    for key, token in placeholders.items():
        text = text.replace(key, token)
    if len(text) <= limit:
        return text
    suffix = "…"
    return text[: max(0, limit - len(suffix))].rstrip() + suffix


def _safe_mission_url(value: object) -> str:
    if not isinstance(value, str):
        return ""
    url = value.strip()
    if not url or len(url) > _URL_MAX_LENGTH or any(ch.isspace() for ch in url):
        return ""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in {"discord.com", "canary.discord.com"}:
        return ""
    if not parsed.path.startswith("/quests/"):
        return ""
    if parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment:
        return ""
    quest_id = parsed.path.removeprefix("/quests/").strip("/")
    if not quest_id or "/" in quest_id or not re.fullmatch(r"[A-Za-z0-9_-]+", quest_id):
        return ""
    return f"https://{parsed.hostname}/quests/{quest_id}"


def _discord_date(value: str) -> str:
    parsed = parse_timestamp(value)
    if parsed is None:
        return ""
    return f"<t:{int(parsed.astimezone(timezone.utc).timestamp())}:d>"


def _country_summary(countries: list[str]) -> str:
    unique: list[str] = []
    seen: set[str] = set()
    for country in countries:
        cleaned = _sanitize_text(country, limit=120)
        if not cleaned:
            continue
        key = cleaned.casefold()
        if key in seen:
            continue
        seen.add(key)
        unique.append(cleaned)

    full = ", ".join(unique)
    if len(full) <= _FIELD_VALUE_LIMIT:
        return full

    included: list[str] = []
    for country in unique:
        candidate = ", ".join(included + [country])
        remaining = len(unique) - len(included) - 1
        suffix = f" … +{remaining} more" if remaining else ""
        if len(candidate) + len(suffix) > _FIELD_VALUE_LIMIT:
            break
        included.append(country)

    remaining = len(unique) - len(included)
    if not included:
        return _sanitize_text(f"{remaining} more countries", limit=_FIELD_VALUE_LIMIT)
    suffix = f" … +{remaining} more"
    base = ", ".join(included)
    value = base + suffix
    if len(value) > _FIELD_VALUE_LIMIT:
        return _sanitize_text(f"{remaining} more countries", limit=_FIELD_VALUE_LIMIT)
    return value


def mission_embed(mission: Mission) -> dict:
    platforms, activities = _task_labels(mission.mission_type)
    fields: list[dict] = []
    safe_url = _safe_mission_url(mission.url)

    if mission.availability == "GLOBAL" and mission.verified:
        fields.append({"name": "Region", "value": "Worldwide (verified)", "inline": True})
    elif mission.countries:
        countries = _country_summary(mission.countries)
        if countries:
            fields.append({"name": "Available In", "value": countries, "inline": False})

    reward = _sanitize_text(mission.reward, limit=_FIELD_VALUE_LIMIT)
    if reward and reward not in {"Not specified", "Not listed by source"}:
        fields.append({"name": "Reward", "value": reward, "inline": True})

    platform_value = _sanitize_text(" · ".join(platforms), limit=_FIELD_VALUE_LIMIT)
    if platform_value:
        fields.append({"name": "Platform", "value": platform_value, "inline": True})

    activity_value = _sanitize_text(" · ".join(activities), limit=_FIELD_VALUE_LIMIT)
    if activity_value:
        fields.append({"name": "Requirement", "value": activity_value, "inline": True})

    starts, expires = _discord_date(mission.starts_at), _discord_date(mission.expires_at)
    if starts and expires:
        window = _sanitize_text(f"{starts} → {expires}", limit=_FIELD_VALUE_LIMIT)
        if window:
            fields.append({"name": "Window", "value": window, "inline": True})
    elif expires:
        fields.append({"name": "Expires", "value": _sanitize_text(expires, limit=_FIELD_VALUE_LIMIT), "inline": True})

    if mission.age_restricted is True:
        fields.append({"name": "Age Restriction", "value": "18+", "inline": True})

    if safe_url:
        fields.append({"name": "Open Mission", "value": f"[View on Discord]({safe_url})", "inline": False})

    title = _sanitize_text(mission.name, limit=_TITLE_LIMIT) or "New mission"
    description = _sanitize_text(
        "A new mission has entered the VOLTRIX intelligence network.",
        limit=_DESCRIPTION_LIMIT,
    )
    author_name = _sanitize_text(BRAND_AUTHOR, limit=_AUTHOR_LIMIT)
    footer_text = _sanitize_text(BRAND_FOOTER, limit=_FOOTER_LIMIT)

    def _total_size(items: list[dict], *, title_value: str = title, description_value: str = description) -> int:
        total = len(title_value) + len(description_value) + len(author_name) + len(footer_text)
        for field in items:
            total += len(field.get("name", "")) + len(field.get("value", ""))
        return total

    def _trim_value(value: str, keep: int) -> str:
        if keep <= 0:
            return ""
        if len(value) <= keep:
            return value
        if keep == 1:
            return "…"
        return value[: keep - 1].rstrip() + "…"

    # Enforce Discord embed total-size budget deterministically.
    total = _total_size(fields)
    if total > _TOTAL_LIMIT:
        # 1) Trim least-critical long fields first (never break the CTA markdown link).
        for field_name in ("Available In", "Reward", "Requirement", "Platform", "Window", "Expires"):
            over = _total_size(fields) - _TOTAL_LIMIT
            if over <= 0:
                break
            for field in fields:
                if field.get("name") != field_name:
                    continue
                value = field.get("value", "")
                if not value:
                    continue
                field["value"] = _trim_value(value, len(value) - over)
                break

        # 2) Drop non-essential fields if still over budget (CTA dropped before truncation).
        for field_name in ("Open Mission", "Age Restriction", "Expires", "Window", "Requirement", "Platform", "Reward", "Available In", "Region"):
            if _total_size(fields) <= _TOTAL_LIMIT:
                break
            kept: list[dict] = []
            removed = False
            for field in fields:
                if not removed and field.get("name") == field_name:
                    removed = True
                    continue
                kept.append(field)
            fields = kept

        # 3) As a final guard, trim description/title (should be rare).
        over = _total_size(fields) - _TOTAL_LIMIT
        if over > 0 and description:
            description = _trim_value(description, len(description) - over)
        over = _total_size(fields) - _TOTAL_LIMIT
        if over > 0 and title:
            title = _trim_value(title, len(title) - over)

    embed = {
        "author": {"name": author_name},
        "title": title,
        "description": description,
        "color": BRAND_COLOR,
        "fields": fields,
        "footer": {"text": footer_text},
    }
    if safe_url:
        embed["url"] = safe_url
    return embed
