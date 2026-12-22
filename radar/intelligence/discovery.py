from radar.models import Mission

def discover(missions: list[Mission], known: dict) -> tuple[list[Mission], list[Mission]]:
    new = [mission for mission in missions if mission.mission_id not in known]
    return new, []
