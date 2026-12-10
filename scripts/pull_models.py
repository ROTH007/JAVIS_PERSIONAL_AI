"""Print the `ollama pull` plan from config/providers.yaml. Stub: performs no network calls.

Run with: cd backend && uv run python ../scripts/pull_models.py
"""

from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parents[1] / "config" / "providers.yaml"


def main() -> None:
    models: dict[str, str] = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["models"]["ollama"]
    print("Pull plan (nothing is executed):")
    for role, model in models.items():
        if model.startswith("CHANGE_ME"):
            print(f"  # {role}: not chosen yet ({model}) - edit config/providers.yaml")
        else:
            print(f"  ollama pull {model}    # {role}")


if __name__ == "__main__":
    main()
