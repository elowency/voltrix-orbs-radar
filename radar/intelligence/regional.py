from radar.models import Mission

def classify_region(mission: Mission) -> str:
    if mission.availability == "GLOBAL" and mission.verified:
        return "GLOBAL"
    if mission.countries:
        return "COUNTRY_RESTRICTED"
    return "UNKNOWN"
