"""Laptop health: turns read-only readings into plain-language findings."""

from archon.modules.system_monitor.service import SystemMonitor, describe_for_model

__all__ = ["SystemMonitor", "describe_for_model"]
