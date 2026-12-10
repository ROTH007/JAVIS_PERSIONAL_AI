from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from archon.container import build_services
from archon.settings import load_settings


def _edit(config_dir: Path, change: Callable[[dict[str, Any]], None]) -> None:
    path = config_dir / "providers.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")


def test_shipped_config_is_valid_and_cloud_is_off() -> None:
    settings = load_settings(env_file=None)
    assert settings.providers.cloud_enabled is False
    assert settings.providers.default_provider == "ollama"
    assert set(settings.permissions.tiers) == {0, 1, 2, 3, 4}
    assert settings.knowledge.revalidation_days["System"] == 30


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d["routing"].update(chat=[["nope", "main"]]), "unknown provider"),
        (lambda d: d["routing"].update(chat=[["ollama", "nope"]]), "no model for role"),
        (lambda d: d["routing"].update(embedding=[["claude", "fast"]]), "never be routed"),
        (lambda d: d["embeddings"].update(provider="claude", model_role="fast"), "never use"),
        (lambda d: d["routing"].update(chat=[]), "is empty"),
        (lambda d: d.update(default_provider="nope"), "not a known provider"),
    ],
)
def test_bad_provider_config_is_a_startup_error(
    config_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    change: Callable[[dict[str, Any]], None],
    message: str,
) -> None:
    _edit(config_dir, change)
    monkeypatch.setenv("ARCHON_CONFIG_DIR", str(config_dir))
    with pytest.raises(ValidationError, match=message):
        load_settings(env_file=None)


def test_fake_override_switches_every_route(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARCHON_PROVIDER_OVERRIDE", "fake")
    config = load_settings(env_file=None).providers
    assert {name for route in config.routing.values() for name, _ in route} == {"fake"}
    assert config.embeddings.provider == "fake"
    assert config.providers["fake"].enabled
    assert config.cloud_enabled is False


@pytest.mark.parametrize(
    ("name", "value"),
    [("ARCHON_PROVIDER_OVERRIDE", "other"), ("FLASK_RUN_HOST", "0.0.0.0")],
)
def test_unsafe_environment_is_rejected(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        load_settings(env_file=None)


def test_key_is_read_from_env_file_and_masked(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("ANTHROPIC_API_KEY=sk-from-file-123456\n", encoding="utf-8")
    settings = load_settings(env_file=env_file)
    assert settings.secrets["ANTHROPIC_API_KEY"].get_secret_value() == "sk-from-file-123456"
    assert "sk-from-file" not in repr(settings)


def test_local_provider_must_stay_on_this_machine(
    config_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _edit(config_dir, lambda d: d["providers"]["ollama"].update(base_url="http://10.0.0.5:11434"))
    monkeypatch.setenv("ARCHON_CONFIG_DIR", str(config_dir))
    with pytest.raises(ValidationError, match="loopback"):
        load_settings(env_file=None)


def test_assistant_name_comes_from_one_config_file(
    config_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert load_settings(env_file=None).app.name == "JAVIS"
    (config_dir / "app.yaml").write_text("name: Friday\n", encoding="utf-8")
    monkeypatch.setenv("ARCHON_CONFIG_DIR", str(config_dir))
    monkeypatch.setenv("ARCHON_PROVIDER_OVERRIDE", "fake")
    monkeypatch.setenv("ARCHON_HISTORY", "memory")
    monkeypatch.setenv("ARCHON_KNOWLEDGE_STORE", "memory")
    services = build_services(load_settings(env_file=None))
    ctx = services.pipeline.run("hello")
    assert ctx.messages[0].content.startswith("You are Friday,")
