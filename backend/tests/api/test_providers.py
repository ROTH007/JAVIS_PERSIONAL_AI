import logging

import pytest
from flask.testing import FlaskClient

from archon.app import create_app
from archon.settings import load_settings
from tests.conftest import FAKE_KEY


def test_list_providers(client: FlaskClient) -> None:
    body = client.get("/api/v1/providers").get_json()
    by_name = {p["name"]: p for p in body["providers"]}
    assert set(by_name) == {"ollama", "claude", "fake"}
    assert by_name["fake"]["health"]["available"]
    assert by_name["claude"]["health"]["detail"] == "cloud is disabled"
    assert by_name["claude"]["models"]["main"]
    assert body["cloud_enabled"] is False


def test_preferences_and_test_endpoint(client: FlaskClient) -> None:
    ok = client.put("/api/v1/providers/preferences", json={"default_provider": "ollama"})
    assert ok.get_json()["default_provider"] == "ollama"
    bad = client.put("/api/v1/providers/preferences", json={"default_provider": "x"})
    assert bad.status_code == 400
    assert client.post("/api/v1/providers/fake/test").get_json()["available"]
    assert client.post("/api/v1/providers/x/test").status_code == 404


def test_settings_round_trip(client: FlaskClient) -> None:
    assert client.put("/api/v1/settings", json={"language": "en"}).status_code == 200
    assert client.put("/api/v1/settings", json={"cloud_enabled": True}).status_code == 400
    assert client.put("/api/v1/settings/secrets/claude-key", json={}).status_code == 400


def test_no_secret_in_responses_or_logs(
    client: FlaskClient, capsys: pytest.CaptureFixture[str]
) -> None:
    new_key = "sk-test-NEW-fedcba9876543210"
    # Re-attach the log handler to the captured stderr.
    create_app(load_settings(env_file=None))
    assert (
        client.put("/api/v1/settings/secrets/claude-key", json={"value": new_key}).status_code
        == 204
    )

    bodies = [
        client.get(path).get_data(as_text=True)
        for path in ("/api/v1/providers", "/api/v1/settings", "/api/v1/system/status")
    ]
    logging.getLogger("archon.test").warning("keys %s %s", FAKE_KEY, new_key)
    logged = capsys.readouterr().err

    assert "[REDACTED]" in logged
    for text in [*bodies, logged]:
        assert FAKE_KEY not in text
        assert new_key not in text
        assert "dbpass-xyz" not in text
