from abc import ABC, abstractmethod
from radar.models import Mission


class MissionSource(ABC):
    name = "unknown"

    @abstractmethod
    def fetch(self) -> list[Mission]:
        raise NotImplementedError
