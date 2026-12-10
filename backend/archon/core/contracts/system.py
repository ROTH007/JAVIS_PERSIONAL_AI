"""Read-only machine readings and the findings derived from them."""

from datetime import datetime
from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, Field

Severity = Literal["ok", "warning", "problem"]


class DiskReading(BaseModel):
    mount: str
    total_gb: float
    free_gb: float
    percent_used: float


class BatteryReading(BaseModel):
    percent: float
    plugged_in: bool
    minutes_left: int | None = None
    health_percent: float | None = None  # full-charge capacity / design capacity
    cycle_count: int | None = None


class TemperatureReading(BaseModel):
    label: str
    celsius: float


class ProcessReading(BaseModel):
    """All processes sharing a name, added together."""

    name: str
    count: int
    cpu_percent: float  # share of the whole machine, as Task Manager shows it
    memory_mb: float


class NetworkReading(BaseModel):
    connected: bool
    interfaces: list[str] = Field(default_factory=list)


class SystemSnapshot(BaseModel):
    """A field that could not be read is None/empty and named in `unavailable`."""

    cpu_percent: float | None = None
    memory_total_gb: float | None = None
    memory_available_gb: float | None = None
    memory_percent: float | None = None
    disks: list[DiskReading] = Field(default_factory=list)
    battery: BatteryReading | None = None
    temperatures: list[TemperatureReading] = Field(default_factory=list)
    top_cpu: list[ProcessReading] = Field(default_factory=list)
    top_memory: list[ProcessReading] = Field(default_factory=list)
    network: NetworkReading | None = None
    uptime_seconds: float | None = None
    unavailable: list[str] = Field(default_factory=list)


class Finding(BaseModel):
    id: str
    severity: Severity
    title: str
    detail: str
    suggestion: str | None = None  # advice for the user; ARCHON never carries it out


class HealthReport(BaseModel):
    checked_at: datetime
    overall: Severity
    findings: list[Finding]
    readings: SystemSnapshot
    summary: str = ""  # a few sentences suited to being read aloud


@runtime_checkable
class SystemProbe(Protocol):
    def snapshot(self) -> SystemSnapshot:
        """Read the machine's state. Must not change anything."""
        ...
