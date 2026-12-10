import pytest
from flask import Flask

from archon.app import create_app
from archon.settings import Settings
from tests.health_helpers import FakeProbe, disk, snapshot


@pytest.fixture
def probe() -> FakeProbe:
    return FakeProbe(snapshot(disks=[disk("C:", 93)]))


@pytest.fixture
def app(settings: Settings, probe: FakeProbe) -> Flask:
    return create_app(settings, probe)


def test_endpoint_returns_findings(app: Flask) -> None:
    response = app.test_client().get("/api/v1/system/health")
    assert response.status_code == 200
    body = response.get_json()
    assert body["overall"] == "warning"
    assert body["findings"][0]["title"] == "Disk C is 93% full"
    assert body["findings"][0]["suggestion"]
    assert body["readings"]["battery"]["health_percent"] == 95
    assert body["checked_at"]


def test_endpoint_is_read_only_and_local(app: Flask) -> None:
    client = app.test_client()
    for method in (client.post, client.put, client.delete):
        assert method("/api/v1/system/health").status_code == 405
    foreign = client.get("/api/v1/system/health", headers={"Host": "evil.example"})
    assert foreign.status_code == 403


@pytest.mark.parametrize("stream", [False, True])
def test_chat_runs_the_check_and_gives_it_to_the_model(
    app: Flask, probe: FakeProbe, stream: bool
) -> None:
    client = app.test_client()
    body = client.post(
        "/api/v1/chat", json={"message": "why is my PC slow?", "stream": stream}
    ).get_json()
    if stream:
        client.get(f"/api/v1/chat/{body['task_id']}/stream").get_data()
    ctx = app.extensions["archon"].pipeline.get(body["task_id"])
    assert (ctx.intent, probe.calls) == ("health_check", 1)
    assert "Disk C is 93% full" in ctx.messages[0].content
    # Only the question and reply are saved, not the readings.
    saved = client.get(f"/api/v1/conversations/{body['conversation_id']}").get_json()
    assert saved["messages"][0]["content"] == "why is my PC slow?"
    assert "93% full" not in saved["messages"][0]["content"]


def test_ordinary_chat_does_not_check(app: Flask, probe: FakeProbe) -> None:
    app.test_client().post("/api/v1/chat", json={"message": "hello"})
    assert probe.calls == 0


def test_failed_check_tells_the_model_not_to_guess(app: Flask, probe: FakeProbe) -> None:
    probe.error = RuntimeError("boom")
    body = app.test_client().post("/api/v1/chat", json={"message": "check my laptop"}).get_json()
    ctx = app.extensions["archon"].pipeline.get(body["task_id"])
    assert "health check failed" in ctx.messages[0].content
