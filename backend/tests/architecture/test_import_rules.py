"""Fails the build if any import breaks the ports-and-adapters dependency rules."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
PROVIDER_NAMES = re.compile(r"ollama|anthropic|claude", re.IGNORECASE)
# settings.py holds the env var name; api/settings.py exposes the write-only key endpoint
# whose path is part of the API spec. Everything else must stay provider-agnostic.
ALLOWED = ("adapters", "modules/ai_providers", "container.py", "settings.py", "api/settings.py")


def test_import_linter_contracts_hold() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "importlinter.cli", "--config", str(BACKEND / "pyproject.toml")],
        cwd=BACKEND,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:  # fall back to the console script name
        result = subprocess.run(
            ["lint-imports"], cwd=BACKEND, capture_output=True, text=True, check=False
        )
    assert result.returncode == 0, result.stdout + result.stderr


def test_provider_names_only_in_allowed_places() -> None:
    offenders = []
    for path in (BACKEND / "archon").rglob("*.py"):
        rel = path.relative_to(BACKEND / "archon").as_posix()
        if rel.startswith(ALLOWED):
            continue
        if PROVIDER_NAMES.search(path.read_text(encoding="utf-8")):
            offenders.append(rel)
    assert offenders == [], f"provider names leaked into: {offenders}"
