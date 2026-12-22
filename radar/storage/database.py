from __future__ import annotations
import json
from pathlib import Path

def load_state(path: Path) -> dict:
    empty = {"schema_version":2,"initialized":False,"missions":{},"last_success":None}
    if not path.exists():
        return empty
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("missions"), dict):
            data.setdefault("schema_version",1)
            data.setdefault("initialized",False)
            data.setdefault("last_success",None)
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return empty

def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(state,indent=2,ensure_ascii=False),encoding="utf-8")
    temporary.replace(path)
