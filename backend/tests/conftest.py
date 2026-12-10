from __future__ import annotations

from collections.abc import Iterator

import pytest
from flask import Flask
from flask.testing import FlaskClient

from archon.adapters.llm.fake_provider import FakeProvider
from archon.app import create_app
from archon.container import build_container
from archon.settings import Settings


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return Settings(_env_file=None, archon_env="test", archon_provider_override="fake")  # type: ignore[call-arg]


@pytest.fixture
def fake() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def app(settings: Settings, fake: FakeProvider) -> Iterator[Flask]:
    container = build_container(settings, providers={"fake": fake})
    yield create_app(container=container)


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()
