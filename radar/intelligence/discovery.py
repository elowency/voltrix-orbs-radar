from radar.models import Mission


def _fingerprint(item) -> tuple:
    if isinstance(item, Mission):
        return (
            item.name, item.mission_type, item.reward, tuple(sorted(item.countries)),
            item.availability, item.url, item.starts_at, item.expires_at, item.age_restricted,
        )
    return (
        item.get("name"), item.get("mission_type"), item.get("reward"),
        tuple(sorted(item.get("countries", []))), item.get("availability"),
        item.get("url", ""), item.get("starts_at", ""), item.get("expires_at", ""),
        item.get("age_restricted"),
    )


def discover(missions: list[Mission], known: dict) -> tuple[list[Mission], list[Mission]]:
    new, updated = [], []
    for mission in missions:
        previous = known.get(mission.mission_id)
        if previous is None:
            new.append(mission)
        elif _fingerprint(previous) != _fingerprint(mission):
            updated.append(mission)
    return new, updated
