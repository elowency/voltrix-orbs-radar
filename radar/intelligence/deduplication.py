def should_notify(mission_id: str, known: dict) -> bool:
    return mission_id not in known
