import re
from datetime import timezone
from urllib.parse import urlparse

import pycountry

from radar.intelligence.eligibility import parse_timestamp
from radar.models import Mission

PLATFORM_LABELS = {
    "DESKTOP": "Desktop", "MOBILE": "Mobile", "PLAYSTATION": "PlayStation",
    "XBOX": "Xbox", "BATTLE_NET": "Battle.net", "STEAM": "Steam", "EPIC": "Epic Games",
}
BRAND_COLOR = 0x168BFF
BRAND_AUTHOR = "VOLTRIX ORBS RADAR  /  MISSION INTELLIGENCE"
BRAND_FOOTER = "VOLTRIX NETWORK  •  ORBS RADAR"

_TITLE_LIMIT = 256
_FIELD_VALUE_LIMIT = 1024
_TOTAL_LIMIT = 6000
_URL_MAX_LENGTH = 200
_MARKDOWN_ESCAPE_RE = re.compile(r"([\\`*_~|>\[\]\(\)])")
_MENTION_RE = re.compile(r"@(everyone|here)", re.IGNORECASE)
_ANGLE_MENTION_RE = re.compile(r"<(@[!&]?\d+|#\d+)>")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_text(value: object, *, limit: int = _FIELD_VALUE_LIMIT) -> str:
    if not isinstance(value, str):
        return ""
    text = _CONTROL_RE.sub("", value).replace("\r", " ").replace("\n", " ").strip()
    if not text:
        return ""
    placeholders: dict[str, str] = {}

    def keep_timestamp(match: re.Match[str]) -> str:
        key = f"TSPLACEHOLDER{len(placeholders)}ENDTS"
        placeholders[key] = match.group(0)
        return key

    text = re.sub(r"<t:\d+:[A-Za-z]>", keep_timestamp, text)
    zwsp = chr(0x200B)
    text = _ANGLE_MENTION_RE.sub(lambda m: "<" + zwsp + m.group(1) + ">", text)
    text = _MENTION_RE.sub(lambda m: "@" + zwsp + m.group(1), text)
    text = _MARKDOWN_ESCAPE_RE.sub(lambda m: "\\" + m.group(1), text)
    for key, token in placeholders.items():
        text = text.replace(key, token)
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def _safe_mission_url(value: object) -> str:
    if not isinstance(value, str):
        return ""
    url = value.strip()
    if not url or len(url) > _URL_MAX_LENGTH or any(ch.isspace() for ch in url):
        return ""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in {"discord.com", "canary.discord.com"}:
        return ""
    if not parsed.path.startswith("/quests/") or parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment:
        return ""
    quest_id = parsed.path.removeprefix("/quests/").strip("/")
    if not quest_id or "/" in quest_id or not re.fullmatch(r"[A-Za-z0-9_-]+", quest_id):
        return ""
    return f"https://{parsed.hostname}/quests/{quest_id}"


def _discord_date(value: str, style: str = "d") -> str:
    parsed = parse_timestamp(value)
    if parsed is None:
        return ""
    return f"<t:{int(parsed.astimezone(timezone.utc).timestamp())}:{style}>"


def _flag(code: str) -> str:
    if not re.fullmatch(r"[A-Z]{2}", code):
        return ""
    return "".join(chr(127397 + ord(char)) for char in code)


def _availability(mission: Mission) -> str:
    if mission.availability == "GLOBAL" and mission.verified:
        return "🌐 Worldwide, verified by source"
    if mission.countries:
        return f"🌍 Country restricted, {len(mission.countries)} eligible " + ("country" if len(mission.countries) == 1 else "countries")
    return "❔ Not provided by source"


def _country_list(mission: Mission) -> str:
    if not mission.countries:
        return ""
    entries = []
    code_by_name = {}
    for code in getattr(mission, "country_codes", []):
        country = pycountry.countries.get(alpha_2=code)
        if country:
            code_by_name[country.name] = code
    for name in mission.countries:
        safe_name = _sanitize_text(name, limit=100)
        if safe_name:
            code = code_by_name.get(name)
            entries.append(f"{_flag(code)} {safe_name}" if code else safe_name)
    value = ", ".join(entries)
    if len(value) <= _FIELD_VALUE_LIMIT:
        return value
    clipped = value[:_FIELD_VALUE_LIMIT - 30].rsplit(", ", 1)[0]
    remaining = max(1, len(entries) - clipped.count(", ") - 1)
    return f"{clipped}, +{remaining} more"


def _task_label(token: str) -> str:
    token = token.upper()
    platform = ""
    for key, label in PLATFORM_LABELS.items():
        if token.endswith(f"_ON_{key}") or token == key:
            platform = label
            break
    if "WATCH_VIDEO" in token:
        activity = "Watch video"
    elif "STREAM" in token:
        activity = "Streaming"
    elif "PLAY" in token or "GAME" in token:
        activity = "Gameplay"
    elif "ACTIVITY" in token or "ACHIEVEMENT" in token:
        activity = "In-game activity"
    else:
        activity = token.replace("_", " ").title()
    if "MOBILE" in token:
        platform = "Mobile"
    return f"{activity} · {platform}" if platform else activity


def mission_embed(mission: Mission) -> dict:
    safe_url = _safe_mission_url(mission.url)
    fields: list[dict] = []

    # Campaign identity and regional information are intentionally separate.
    origin = _sanitize_text(getattr(mission, "origin_country", ""), limit=120) or "Unknown, not supplied by source"
    fields.append({"name": "🌐  MISSION ORIGIN", "value": origin, "inline": True})
    fields.append({"name": "📍  AVAILABILITY", "value": _availability(mission), "inline": True})

    country_list = _country_list(mission)
    if country_list:
        fields.append({"name": "🗺️  ELIGIBLE COUNTRIES", "value": country_list, "inline": False})

    app_name = _sanitize_text(getattr(mission, "application_name", ""), limit=180)
    app_id = _sanitize_text(getattr(mission, "application_id", ""), limit=100)
    app_lines = []
    if app_name:
        app_lines.append(app_name)
    if app_id:
        app_lines.append(f"Application ID: `{app_id}`")
    if app_lines:
        fields.append({"name": "🎮  CAMPAIGN / APPLICATION", "value": "\n".join(app_lines), "inline": True})

    starts = _discord_date(mission.starts_at)
    expires = _discord_date(mission.expires_at)
    if starts or expires:
        schedule = f"Starts: {starts or 'Not specified'}\nExpires: {expires or 'Not specified'}"
        if expires:
            schedule += f"\nRemaining: {_discord_date(mission.expires_at, 'R')}"
        fields.append({"name": "🕒  MISSION WINDOW", "value": schedule, "inline": True})

    tasks = list(dict.fromkeys(getattr(mission, "task_details", []) or [p.strip() for p in mission.mission_type.split(",") if p.strip() and p.strip().casefold() not in {"unknown", "discord quest"}]))
    if tasks:
        task_lines = [f"• {_sanitize_text(_task_label(task), limit=180)}" for task in tasks[:12]]
        if len(tasks) > 12:
            task_lines.append(f"• +{len(tasks) - 12} additional objectives")
        fields.append({"name": "🎯  OBJECTIVES", "value": "\n".join(task_lines), "inline": False})

    reward = _sanitize_text(mission.reward, limit=500)
    if reward and reward not in {"Not specified", "Not listed by source"}:
        sku_ids = getattr(mission, "reward_sku_ids", [])
        reward_value = f"**{reward}**"
        if sku_ids:
            reward_value += "\n" + "SKU: " + ", ".join(f"`{_sanitize_text(str(sku), limit=80)}`" for sku in sku_ids[:5])
        fields.append({"name": "💎  REWARD", "value": reward_value, "inline": True})

    if mission.age_restricted is True:
        fields.append({"name": "🔞  AGE REQUIREMENT", "value": "Age gate applies", "inline": True})

    features = getattr(mission, "feature_flags", [])
    if features:
        feature_text = ", ".join(_sanitize_text(str(item), limit=80) for item in features[:10])
        if feature_text:
            fields.append({"name": "⚙️  FEATURES", "value": feature_text, "inline": True})

    fields.append({"name": "🆔  QUEST REFERENCE", "value": f"`{_sanitize_text(mission.mission_id, limit=100)}`", "inline": True})
    if safe_url:
        fields.append({"name": "🔗  MISSION ACCESS", "value": f"[Open Discord Quest]({safe_url})", "inline": False})

    title = _sanitize_text(mission.name, limit=_TITLE_LIMIT) or "New mission"
    description = "A new opportunity has been detected by the VOLTRIX mission intelligence network."
    author_name = BRAND_AUTHOR
    footer_text = BRAND_FOOTER

    def total_size() -> int:
        return len(title) + len(description) + len(author_name) + len(footer_text) + sum(len(f["name"]) + len(f["value"]) for f in fields)

    # Respect Discord's 25-field and 6000-character embed limits.
    fields = fields[:25]
    while total_size() > _TOTAL_LIMIT and fields:
        # Keep the access link and quest reference whenever possible.
        removable = next((i for i, f in enumerate(fields) if f["name"] not in {"🔗  MISSION ACCESS", "🆔  QUEST REFERENCE"}), None)
        if removable is None:
            break
        fields.pop(removable)
    if total_size() > _TOTAL_LIMIT:
        description = description[:max(0, len(description) - (total_size() - _TOTAL_LIMIT) - 1)] + "…"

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
