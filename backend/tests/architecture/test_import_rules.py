import re
from pathlib import Path

from importlinter.cli import lint_imports

BACKEND = Path(__file__).resolve().parents[2]
VENDOR_NAMES = re.compile(r"ollama|anthropic|claude", re.IGNORECASE)


def test_import_contracts_hold(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(BACKEND)
    assert lint_imports(no_cache=True) == 0


def test_vendor_names_stay_behind_the_adapters() -> None:
    allowed = ("adapters/", "modules/ai_providers/")
    offenders = [
        path.relative_to(BACKEND).as_posix()
        for path in (BACKEND / "archon").rglob("*.py")
        if not path.relative_to(BACKEND / "archon").as_posix().startswith(allowed)
        and VENDOR_NAMES.search(path.read_text(encoding="utf-8"))
    ]
    assert offenders == []
