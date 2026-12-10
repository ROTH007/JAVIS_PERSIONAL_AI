from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from archon.settings import DEFAULT_CONFIG_DIR, ProvidersConfig, load_providers_config


def _base() -> dict:
    return yaml.safe_load((DEFAULT_CONFIG_DIR / "providers.yaml").read_text(encoding="utf-8"))


def test_shipped_config_is_valid() -> None:
    cfg = load_providers_config(DEFAULT_CONFIG_DIR / "providers.yaml")
    assert cfg.cloud_enabled is False
    assert cfg.default_provider == "ollama"
    assert cfg.routing["chat"][0].provider == "ollama"
    assert cfg.model_for("claude", "main") == "claude-sonnet-5-5"


def test_unknown_provider_in_route_fails() -> None:
    data = _base()
    data["routing"]["chat"] = [["nope", "main"]]
    with pytest.raises(ValidationError, match="unknown provider 'nope'"):
        ProvidersConfig.model_validate(data)


def test_missing_model_role_fails() -> None:
    data = _base()
    data["routing"]["chat"] = [["ollama", "giant"]]
    with pytest.raises(ValidationError, match="no model role 'giant'"):
        ProvidersConfig.model_validate(data)


def test_embedding_route_on_cloud_fails() -> None:
    data = _base()
    data["models"]["claude"]["embed"] = "x"
    data["routing"]["embedding"] = [["claude", "embed"]]
    with pytest.raises(ValidationError, match="never use a cloud provider"):
        ProvidersConfig.model_validate(data)


def test_embeddings_provider_must_be_local() -> None:
    data = _base()
    data["models"]["claude"]["embed"] = "x"
    data["embeddings"]["provider"] = "claude"
    with pytest.raises(ValidationError, match="local provider"):
        ProvidersConfig.model_validate(data)


def test_default_provider_must_exist(tmp_path: Path) -> None:
    data = _base()
    data["default_provider"] = "ghost"
    path = tmp_path / "providers.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    with pytest.raises(ValidationError, match="default_provider"):
        load_providers_config(path)
