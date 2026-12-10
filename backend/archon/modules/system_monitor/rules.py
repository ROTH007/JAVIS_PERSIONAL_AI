"""Health rules. Pure functions: readings in, findings out. Suggestions are text only."""

from archon.core.contracts.system import Finding, ProcessReading, Severity, SystemSnapshot

DISK_WARNING, DISK_PROBLEM = 85, 95
MEMORY_WARNING, MEMORY_PROBLEM = 80, 92
CPU_WARNING = 85
BATTERY_HEALTH_WARNING, BATTERY_HEALTH_PROBLEM = 80, 60
BATTERY_CHARGE_WARNING, BATTERY_CHARGE_PROBLEM = 20, 10
TEMPERATURE_WARNING, TEMPERATURE_PROBLEM = 80, 90
UPTIME_WARNING_DAYS = 7

# Parts of Windows: never suggest that the user close these.
SYSTEM_PROCESSES = frozenset(
    {
        "system",
        "registry",
        "memcompression",
        "memory compression",
        "svchost.exe",
        "csrss.exe",
        "wininit.exe",
        "winlogon.exe",
        "services.exe",
        "lsass.exe",
        "smss.exe",
        "dwm.exe",
        "explorer.exe",
        "fontdrvhost.exe",
        "msmpeng.exe",
        "vmmem",
        "vmmemwsl",
    }
)

_ORDER = {"problem": 0, "warning": 1, "ok": 2}


def _closable(processes: list[ProcessReading]) -> list[ProcessReading]:
    return [p for p in processes if p.name.lower() not in SYSTEM_PROCESSES]


def _above(value: float, warning: float, problem: float) -> Severity:
    shown = round(value)  # judge the number the user is shown
    if shown >= problem:
        return "problem"
    return "warning" if shown >= warning else "ok"


def disk_findings(s: SystemSnapshot) -> list[Finding]:
    findings = []
    for disk in s.disks:
        severity = _above(disk.percent_used, DISK_WARNING, DISK_PROBLEM)
        name = disk.mount.removesuffix(":") or disk.mount
        findings.append(
            Finding(
                id=f"disk-{name.lower()}",
                severity=severity,
                title=f"Disk {name} is {disk.percent_used:.0f}% full",
                detail=f"{disk.free_gb:g} GB free of {disk.total_gb:g} GB.",
                suggestion=None
                if severity == "ok"
                else "Empty the Recycle Bin, check your Downloads folder, and use Settings > "
                "System > Storage to see what takes the space.",
            )
        )
    return findings


def memory_findings(s: SystemSnapshot) -> list[Finding]:
    if s.memory_percent is None:
        return []
    severity = _above(s.memory_percent, MEMORY_WARNING, MEMORY_PROBLEM)
    suggestion = None
    if severity != "ok":
        suggestion = "Close apps or browser tabs you are not using."
        heavy = ", ".join(
            f"{p.name} ({p.memory_mb / 1024:.1f} GB)" for p in _closable(s.top_memory)[:2]
        )
        if heavy:
            suggestion += f" The biggest right now: {heavy}."
    return [
        Finding(
            id="memory",
            severity=severity,
            title=f"Memory is {s.memory_percent:.0f}% in use",
            detail=f"{s.memory_available_gb:g} GB free of {s.memory_total_gb:g} GB.",
            suggestion=suggestion,
        )
    ]


def cpu_findings(s: SystemSnapshot) -> list[Finding]:
    if s.cpu_percent is None:
        return []
    severity: Severity = "warning" if s.cpu_percent >= CPU_WARNING else "ok"
    suggestion = None
    if severity != "ok":
        suggestion = "Wait a minute and check again; a short spike is normal."
        busiest = _closable(s.top_cpu)
        if busiest:
            suggestion += f" If it stays high, look at {busiest[0].name} in Task Manager."
    return [
        Finding(
            id="cpu",
            severity=severity,
            title=f"Processor is {s.cpu_percent:.0f}% busy",
            detail="Measured over one second, just now.",
            suggestion=suggestion,
        )
    ]


def battery_findings(s: SystemSnapshot) -> list[Finding]:
    battery = s.battery
    if battery is None:
        return []

    charge: Severity = "ok"
    if not battery.plugged_in:
        if battery.percent <= BATTERY_CHARGE_PROBLEM:
            charge = "problem"
        elif battery.percent <= BATTERY_CHARGE_WARNING:
            charge = "warning"
    state = "Plugged in." if battery.plugged_in else "Running on battery."
    if not battery.plugged_in and battery.minutes_left:
        state += f" About {battery.minutes_left} minutes left."
    findings = [
        Finding(
            id="battery-charge",
            severity=charge,
            title=f"Battery is at {battery.percent:.0f}%",
            detail=state,
            suggestion=None if charge == "ok" else "Plug in the charger.",
        )
    ]

    health = battery.health_percent
    if health is None:
        return findings
    severity: Severity = "ok"
    suggestion = None
    if health < BATTERY_HEALTH_PROBLEM:
        severity = "problem"
        suggestion = "The battery is badly worn. Consider having it replaced."
    elif health < BATTERY_HEALTH_WARNING:
        severity = "warning"
        suggestion = (
            "The battery has worn down. If your laptop maker offers a charge limit "
            "(for example in MyASUS), turning it on slows further wear."
        )
    detail = f"It holds {health:.0f}% of the charge it held when new."
    if battery.cycle_count:
        detail += f" {battery.cycle_count} charge cycles."
    findings.append(
        Finding(
            id="battery-health",
            severity=severity,
            title=f"Battery health is {health:.0f}%",
            detail=detail,
            suggestion=suggestion,
        )
    )
    return findings


def temperature_findings(s: SystemSnapshot) -> list[Finding]:
    if not s.temperatures:
        return []
    hottest = max(s.temperatures, key=lambda t: t.celsius)
    severity = _above(hottest.celsius, TEMPERATURE_WARNING, TEMPERATURE_PROBLEM)
    return [
        Finding(
            id="temperature",
            severity=severity,
            title=f"Temperature is {hottest.celsius:.0f} °C",
            detail=f"Reported by sensor {hottest.label}; it may not be the processor itself.",
            suggestion=None
            if severity == "ok"
            else "Put the laptop on a hard flat surface, keep the vents clear and close "
            "heavy apps.",
        )
    ]


def network_findings(s: SystemSnapshot) -> list[Finding]:
    if s.network is None:
        return []
    connected = s.network.connected
    return [
        Finding(
            id="network",
            severity="ok" if connected else "problem",
            title="Network is connected" if connected else "No network connection",
            detail=f"Active: {', '.join(s.network.interfaces)}. Internet access was not tested."
            if connected
            else "No network adapter has an address.",
            suggestion=None
            if connected
            else "Check that Wi-Fi is on and flight mode is off, or reconnect the cable.",
        )
    ]


def uptime_findings(s: SystemSnapshot) -> list[Finding]:
    if s.uptime_seconds is None:
        return []
    days, remainder = divmod(int(s.uptime_seconds), 86400)
    hours = remainder // 3600
    severity: Severity = "warning" if days >= UPTIME_WARNING_DAYS else "ok"
    if days:
        span = f"{days} day{'s' if days != 1 else ''} {hours} h"
    else:
        span = f"{hours} h {remainder % 3600 // 60} min"
    return [
        Finding(
            id="uptime",
            severity=severity,
            title=f"Running for {span}",
            detail="Time since Windows last started fully.",
            suggestion=None
            if severity == "ok"
            else "Use Restart (not Shut down) to start Windows fresh.",
        )
    ]


RULES = (
    disk_findings,
    memory_findings,
    cpu_findings,
    battery_findings,
    temperature_findings,
    network_findings,
    uptime_findings,
)


def evaluate(snapshot: SystemSnapshot) -> list[Finding]:
    """All findings, most serious first."""
    findings = [finding for rule in RULES for finding in rule(snapshot)]
    return sorted(findings, key=lambda f: _ORDER[f.severity])
