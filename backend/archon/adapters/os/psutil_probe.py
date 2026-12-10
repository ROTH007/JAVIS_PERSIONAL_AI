"""SystemProbe built on psutil, plus Windows sensors psutil does not cover."""

import logging
import os
import socket
import time
from collections.abc import Callable
from typing import TypeVar

import psutil

from archon.adapters.os import windows_sensors
from archon.core.contracts.system import (
    BatteryReading,
    DiskReading,
    NetworkReading,
    ProcessReading,
    SystemSnapshot,
    TemperatureReading,
)

log = logging.getLogger(__name__)

SAMPLE_SECONDS = 1.0
TOP_N = 5
GB = 1024**3
MB = 1024**2
# Adapters that are "up" without meaning the machine is on a network.
VIRTUAL_ADAPTERS = ("loopback", "vethernet", "vmware", "virtualbox", "bluetooth", "docker", "wsl")

T = TypeVar("T")


def _disks() -> list[DiskReading]:
    disks = []
    for partition in psutil.disk_partitions(all=False):
        if "cdrom" in partition.opts or not partition.fstype:
            continue
        try:
            usage = psutil.disk_usage(partition.mountpoint)
        except OSError:
            continue  # empty card reader, locked drive, ...
        disks.append(
            DiskReading(
                mount=partition.mountpoint.rstrip("\\") or partition.mountpoint,
                total_gb=round(usage.total / GB, 1),
                free_gb=round(usage.free / GB, 1),
                percent_used=usage.percent,
            )
        )
    return disks


def _battery() -> BatteryReading | None:
    battery = psutil.sensors_battery()
    if battery is None:
        return None
    seconds = battery.secsleft
    wear = windows_sensors.battery_wear()
    return BatteryReading(
        percent=round(battery.percent),
        plugged_in=bool(battery.power_plugged),
        minutes_left=int(seconds // 60) if seconds and seconds > 0 else None,
        health_percent=wear.health_percent if wear else None,
        cycle_count=wear.cycle_count if wear else None,
    )


def _temperatures() -> list[TemperatureReading]:
    reader = getattr(psutil, "sensors_temperatures", None)  # not available on Windows
    if reader is None:
        return windows_sensors.thermal_zones()
    return [
        TemperatureReading(label=entry.label or chip, celsius=entry.current)
        for chip, entries in reader().items()
        for entry in entries
    ]


def _network() -> NetworkReading:
    addresses = psutil.net_if_addrs()
    active = []
    for name, stats in psutil.net_if_stats().items():
        if not stats.isup or any(v in name.lower() for v in VIRTUAL_ADAPTERS):
            continue
        if any(
            a.family == socket.AF_INET and not a.address.startswith(("127.", "169.254."))
            for a in addresses.get(name, [])
        ):
            active.append(name)
    return NetworkReading(connected=bool(active), interfaces=active)


def _cpu_and_processes() -> tuple[float, list[ProcessReading]]:
    """Sample CPU use for the machine and each process over the same short interval."""
    processes = []
    for process in psutil.process_iter(["name"]):
        if process.pid in (0, os.getpid()):  # System Idle Process, and this check itself
            continue
        try:
            process.cpu_percent(None)  # the first call only starts the measurement
        except psutil.Error:
            continue
        processes.append(process)
    total = psutil.cpu_percent(interval=SAMPLE_SECONDS)

    cores = psutil.cpu_count() or 1
    grouped: dict[str, tuple[int, float, float]] = {}  # name -> count, cpu, bytes
    for process in processes:
        try:
            with process.oneshot():
                cpu = process.cpu_percent(None) / cores
                memory = process.memory_info().rss
        except psutil.Error:
            continue  # exited, or protected by Windows
        name = process.info["name"] or "unknown"
        count, cpu_sum, memory_sum = grouped.get(name, (0, 0.0, 0.0))
        grouped[name] = (count + 1, cpu_sum + cpu, memory_sum + memory)
    readings = [
        ProcessReading(
            name=name,
            count=count,
            cpu_percent=round(min(cpu, 100.0), 1),
            memory_mb=round(memory / MB),
        )
        for name, (count, cpu, memory) in grouped.items()
    ]
    return total, readings


class PsutilSystemProbe:
    def snapshot(self) -> SystemSnapshot:
        unavailable: list[str] = []

        def read(label: str, reader: Callable[[], T]) -> T | None:
            try:
                return reader()
            except Exception as exc:  # one broken sensor must not sink the whole check
                log.warning("could not read %s: %s", label, type(exc).__name__)
                unavailable.append(label)
                return None

        sampled = read("processor and processes", _cpu_and_processes)
        memory = read("memory", psutil.virtual_memory)
        disks = read("disks", _disks)
        battery = read("battery", _battery)
        temperatures = read("temperature", _temperatures)
        network = read("network", _network)
        uptime = read("uptime", lambda: time.time() - psutil.boot_time())

        if temperatures == []:
            unavailable.append("temperature")
        if battery is not None and battery.health_percent is None:
            unavailable.append("battery health")
        cpu, processes = sampled if sampled else (None, [])
        return SystemSnapshot(
            cpu_percent=cpu,
            memory_total_gb=round(memory.total / GB, 1) if memory else None,
            memory_available_gb=round(memory.available / GB, 1) if memory else None,
            memory_percent=memory.percent if memory else None,
            disks=disks or [],
            battery=battery,
            temperatures=temperatures or [],
            top_cpu=sorted(processes, key=lambda p: p.cpu_percent, reverse=True)[:TOP_N],
            top_memory=sorted(processes, key=lambda p: p.memory_mb, reverse=True)[:TOP_N],
            network=network,
            uptime_seconds=uptime,
            unavailable=unavailable,
        )
