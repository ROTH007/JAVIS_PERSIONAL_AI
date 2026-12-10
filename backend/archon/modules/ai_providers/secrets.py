"""Holder for provider API keys: written from outside, never read back out through the API.

Values are kept in memory only. TODO(phase-2): persist in the OS credential store.
"""

from collections.abc import Mapping

# Public identifier of the cloud key, used in the settings API path.
CLOUD_KEY_ID = "claude-key"
CLOUD_KEY_PROVIDER = "claude"


class SecretStore:
    def __init__(self, initial: Mapping[str, str] | None = None) -> None:
        self._values = {k: v for k, v in (initial or {}).items() if v}

    def set(self, name: str, value: str) -> None:
        self._values[name] = value

    def has(self, name: str) -> bool:
        return name in self._values

    def values(self) -> list[str]:
        """For log redaction only. Never serialise the result."""
        return list(self._values.values())

    def __repr__(self) -> str:
        return f"SecretStore({sorted(self._values)})"
