"""A scripted machine for tests."""

from typing import Any

from archon.core.contracts.system import (
    BatteryReading,
    DiskReading,
    NetworkReading,
    ProcessReading,
    SystemSnapshot,
    TemperatureReading,
)


def disk(mount: str = "C:", percent: float = 50) -> DiskReading:
    return DiskReading(mount=mount, total_gb=100, free_gb=100 - percent, percent_used=percent)


def process(name: str, cpu: float = 1, memory_mb: float = 100) -> ProcessReading:
    return ProcessReading(name=name, count=1, cpu_percent=cpu, memory_mb=memory_mb)


def snapshot(**changes: Any) -> SystemSnapshot:
    """A healthy laptop, with `changes` applied."""
    values: dict[str, Any] = {
        "cpu_percent": 10,
        "memory_total_gb": 16,
        "memory_available_gb": 8,
        "memory_percent": 50,
        "disks": [disk()],
        "battery": BatteryReading(percent=80, plugged_in=True, health_percent=95),
        "temperatures": [TemperatureReading(label="TZ", celsius=50)],
        "top_cpu": [process("editor.exe", cpu=5)],
        "top_memory": [process("browser.exe", memory_mb=2048)],
        "network": NetworkReading(connected=True, interfaces=["Wi-Fi"]),
        "uptime_seconds": 3600,
    }
    return SystemSnapshot.model_validate({**values, **changes})


class FakeProbe:
    def __init__(self, reading: SystemSnapshot | None = None, error: Exception | None = None):
        self.reading = reading or snapshot()
        self.error = error
        self.calls = 0

    def snapshot(self) -> SystemSnapshot:
        self.calls += 1
        if self.error:
            raise self.error
        return self.reading
