from radar.models import Mission


def classify_region(mission: Mission) -> str:
    # Only the provider's explicit is_global flag can produce GLOBAL.
    if mission.availability == "GLOBAL" and mission.verified:
        return "GLOBAL"
    if mission.countries:
        return "REGIONAL" if len(mission.countries) == 1 else "MULTI-REGION"
    return "UNKNOWN"
