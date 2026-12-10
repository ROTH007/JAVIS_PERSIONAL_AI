"""Print the `ollama pull` plan for the models configured in config/providers.yaml.

Phase 1 stub: this only reads the config and prints commands. It makes no network calls.
Later it will run the pulls and record model digests for reproducible evaluation runs.
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parent.parent / "config" / "providers.yaml"


def main() -> int:
    data = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    models = data.get("models", {}).get("ollama", {})
    if not models:
        print("No Ollama models configured.")
        return 1
    print("# Run these on the host where Ollama is installed:")
    for role, model in models.items():
        marker = "  # set a real model name first" if str(model).startswith("CHANGE_ME") else ""
        print(f"ollama pull {model}   # role: {role}{marker}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
