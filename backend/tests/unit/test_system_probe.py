"""The real probe: parsing is checked exactly, live readings only for being sensible."""

import sys

import pytest

from archon.adapters.os import psutil_probe, windows_sensors
from archon.core.contracts.system import SystemProbe


def test_thermal_conversion_rejects_nonsense() -> None:
    reading = windows_sensors.thermal_reading("\\_TZ.THRM", 3252)
    assert reading is not None
    assert (reading.label, reading.celsius) == ("TZ.THRM", 52.1)
    assert windows_sensors.thermal_reading("x", 0) is None
    assert windows_sensors.thermal_reading("x", 9000) is None


def test_battery_wear() -> None:
    wear = windows_sensors.wear_from(42000, 34921, 561)
    assert wear is not None and (wear.health_percent, wear.cycle_count) == (83.1, 561)
    assert windows_sensors.wear_from(40000, 41000, 0).health_percent == 100  # type: ignore[union-attr]
    assert windows_sensors.wear_from(0, 34921, 1) is None
    assert windows_sensors.wear_from(42000, 0xFFFFFFFF, 1) is None


def test_a_broken_sensor_is_reported_not_raised(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken() -> None:
        raise OSError("denied")

    monkeypatch.setattr(psutil_probe, "SAMPLE_SECONDS", 0.05)
    monkeypatch.setattr(psutil_probe, "_disks", broken)
    monkeypatch.setattr(psutil_probe, "_temperatures", lambda: [])
    reading = psutil_probe.PsutilSystemProbe().snapshot()
    assert reading.disks == []
    assert {"disks", "temperature"} <= set(reading.unavailable)
    assert reading.memory_percent is not None


def test_live_snapshot() -> None:
    probe: SystemProbe = psutil_probe.PsutilSystemProbe()
    reading = probe.snapshot()
    assert 0 <= (reading.cpu_percent or 0) <= 100
    assert 0 < (reading.memory_percent or 0) <= 100
    assert reading.disks and 0 < len(reading.top_memory) <= 5
    assert reading.uptime_seconds and reading.uptime_seconds > 0
    if sys.platform == "win32":
        assert all(0 < t.celsius < 130 for t in reading.temperatures)
