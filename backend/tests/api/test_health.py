import pytest
from flask.testing import FlaskClient


def test_health(client: FlaskClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_system_status(client: FlaskClient) -> None:
    body = client.get("/api/v1/system/status").get_json()
    assert body["provider_override"] == "fake"
    assert body["database"] == {"reachable": False}
    assert any(p["provider"] == "fake" and p["available"] for p in body["providers"])


def test_foreign_host_header_is_rejected(client: FlaskClient) -> None:
    response = client.get("/api/v1/health", headers={"Host": "evil.example"})
    assert response.status_code == 403


def test_chat_and_stream(client: FlaskClient) -> None:
    body = client.post("/api/v1/chat", json={"message": "ping"}).get_json()
    assert body["provider"] == "fake"
    assert "ping" in body["reply"]
    stream = client.get(f"/api/v1/chat/{body['task_id']}/stream")
    assert stream.mimetype == "text/event-stream"
    text = stream.get_data(as_text=True)
    assert text.count('"token"') == len(body["reply"].split(" "))
    assert text.endswith("event: done\ndata: {}\n\n")


def test_streaming_task_generates_on_demand(client: FlaskClient) -> None:
    body = client.post("/api/v1/chat", json={"message": "ping", "stream": True}).get_json()
    assert set(body) == {"task_id", "conversation_id"}
    url = f"/api/v1/chat/{body['task_id']}/stream"
    first = client.get(url).get_data(as_text=True)
    assert "ping" in first and first.endswith("event: done\ndata: {}\n\n")
    assert "ping" in client.get(url).get_data(as_text=True)  # replay, not regenerate


def test_chat_errors(client: FlaskClient) -> None:
    assert client.post("/api/v1/chat", json={}).status_code == 400
    assert client.post("/api/v1/chat", data="message=hi").status_code == 400
    assert client.get("/api/v1/chat/unknown/stream").status_code == 404


@pytest.mark.parametrize("path", ["knowledge", "memory", "approvals", "audit"])
def test_unbuilt_areas_return_501(client: FlaskClient, path: str) -> None:
    response = client.get(f"/api/v1/{path}")
    assert response.status_code == 501
    assert "error" in response.get_json()
