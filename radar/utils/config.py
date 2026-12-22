from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


@dataclass(frozen=True)
class Settings:
    webhook_url: str
    state_path: Path
    log_level: str
    timeout: int
    api_base: str


def load_settings() -> Settings:
    return Settings(
        webhook_url=os.getenv("DISCORD_WEBHOOK_URL", "").strip(),
        state_path=Path(os.getenv("RADAR_STATE_PATH", "data/state.json")),
        log_level=os.getenv("RADAR_LOG_LEVEL", "INFO").upper(),
        timeout=max(5, int(os.getenv("HTTP_TIMEOUT_SECONDS", "20"))),
        api_base=os.getenv("DISCORDQUEST_API_BASE", "https://api.discordquest.com/api").rstrip("/"),
    )
