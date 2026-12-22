IMPORTANT_FIELDS = ("name", "mission_type", "reward", "countries", "availability", "url", "expires_at")


def important_change(old: dict, new: dict) -> bool:
    return any(old.get(field) != new.get(field) for field in IMPORTANT_FIELDS)
