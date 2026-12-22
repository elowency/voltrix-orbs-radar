from radar.models import Mission


def mission_to_dict(mission: Mission, notified: bool = False) -> dict:
    return {
        "name": mission.name,
        "mission_type": mission.mission_type,
        "reward": mission.reward,
        "countries": mission.countries,
        "availability": mission.availability,
        "url": mission.url,
        "starts_at": mission.starts_at,
        "expires_at": mission.expires_at,
        "age_restricted": mission.age_restricted,
        "source": mission.source,
        "verified": mission.verified,
        "notified": notified,
    }
