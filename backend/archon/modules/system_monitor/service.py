"""System monitoring. Not implemented yet."""


class SystemMonitor:
    """Reads machine state through an OS adapter."""

    def snapshot(self) -> dict[str, float]:
        raise NotImplementedError
