from radar.sources.base import MissionSource


class SecondarySource(MissionSource):
    """Placeholder adapter for future independently verified providers.

    Add a provider only after its public API, terms, and data schema are reviewed.
    """

    name = "secondary-not-configured"

    def fetch(self):
        return []
