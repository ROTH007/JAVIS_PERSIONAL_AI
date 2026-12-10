"""Shared fixtures. The app is always wired with FakeProvider + FakeEmbedder."""

from pathlib import Path

import pytest
from flask import Flask
from flask.testing import FlaskClient

from archon.app import create_app
from archon.settings import Settings, load_settings

FAKE_KEY = "sk-test-FAKE-0123456789abcdef"


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the developer's real environment out of the tests."""
    for name in (
        "ANTHROPIC_API_KEY",
        "DATABASE_URL",
        "ARCHON_ENV",
        "ARCHON_PROVIDER_OVERRIDE",
        "ARCHON_HISTORY",
        "ARCHON_KNOWLEDGE_STORE",
        "ARCHON_CONFIG_DIR",
        "ARCHON_MODELS_DIR",
        "FLASK_RUN_HOST",
        "FLASK_RUN_PORT",
        "WEATHER_CITY",
        "WEATHER_LATITUDE",
        "WEATHER_LONGITUDE",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("ARCHON_PROVIDER_OVERRIDE", "fake")
    monkeypatch.setenv("ARCHON_HISTORY", "memory")
    monkeypatch.setenv("ARCHON_KNOWLEDGE_STORE", "memory")
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    # Nothing listens on port 1, so status checks fail fast without a database.
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://archon:dbpass-xyz@127.0.0.1:1/archon")
    return load_settings(env_file=None)


@pytest.fixture
def app(settings: Settings) -> Flask:
    return create_app(settings)


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


@pytest.fixture
def config_dir(tmp_path: Path) -> Path:
    """A writable copy of config/."""
    source = Path(__file__).resolve().parents[2] / "config"
    for file in source.glob("*.yaml"):
        (tmp_path / file.name).write_text(file.read_text(encoding="utf-8"), encoding="utf-8")
    return tmp_path
