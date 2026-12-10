from __future__ import annotations

from flask.testing import FlaskClient

SECRET = "sk-ant-test-THIS-MUST-NEVER-LEAK-1234"


def test_list_providers(client: FlaskClient) -> None:
    data = client.get("/api/v1/providers").get_json()
    assert data["override"] == "fake"
    assert data["cloud_enabled"] is False
    assert [p["name"] for p in data["providers"]] == ["fake"]
    assert all(step["provider"] == "fake" for steps in data["routes"].values() for step in steps)


def test_test_provider_endpoint(client: FlaskClient) -> None:
    assert client.post("/api/v1/providers/fake/test").get_json()["available"] is True
    assert client.post("/api/v1/providers/ghost/test").status_code == 404


def test_preferences_update(client: FlaskClient) -> None:
    res = client.put("/api/v1/providers/preferences", json={"cloud_enabled": True})
    assert res.status_code == 200 and res.get_json()["cloud_enabled"] is True
    assert (
        client.put("/api/v1/providers/preferences", json={"default_provider": "ghost"}).status_code
        == 400
    )


def test_chat_non_streaming(client: FlaskClient) -> None:
    res = client.post("/api/v1/chat", json={"message": "hello", "stream": False})
    assert res.status_code == 200
    body = res.get_json()
    assert "hello" in body["reply"]["text"]
    assert body["trace"][-1] == "memory"


def test_chat_streaming(client: FlaskClient) -> None:
    start = client.post("/api/v1/chat", json={"message": "stream me"})
    assert start.status_code == 202
    stream = client.get(start.get_json()["stream_url"])
    text = stream.get_data(as_text=True)
    assert stream.mimetype == "text/event-stream"
    assert "event: token" in text and "event: done" in text and "stream" in text


def test_chat_validation(client: FlaskClient) -> None:
    assert client.post("/api/v1/chat", json={"message": ""}).status_code == 400
    assert (
        client.post("/api/v1/chat", json={"message": "x", "task_type": "nope"}).status_code == 400
    )
    assert client.get("/api/v1/chat/unknown/stream").status_code == 404


def test_secret_never_leaks(client: FlaskClient, caplog) -> None:  # type: ignore[no-untyped-def]
    assert (
        client.put("/api/v1/settings/secrets/claude-key", json={"api_key": SECRET}).status_code
        == 204
    )
    for path in ("/api/v1/providers", "/api/v1/settings", "/api/v1/system/status"):
        assert SECRET not in client.get(path).get_data(as_text=True)
    assert client.get("/api/v1/settings").get_json()["claude_key_set"] is True
    assert SECRET not in caplog.text


def test_log_redaction() -> None:
    from archon.logging import redact

    assert SECRET not in redact(f"calling with {SECRET}")
    assert "hunter2" not in redact("password=hunter2")
    assert "abc" not in redact("x", ["abc"]) and redact("abc", ["abc"]) == "***redacted***"
