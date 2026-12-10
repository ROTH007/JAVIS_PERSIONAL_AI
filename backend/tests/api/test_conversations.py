from flask import Flask
from flask.testing import FlaskClient

from archon.app import create_app
from archon.settings import load_settings


def _say(client: FlaskClient, message: str, **extra: object) -> dict[str, str]:
    response = client.post("/api/v1/chat", json={"message": message, **extra})
    assert response.status_code == 200
    body: dict[str, str] = response.get_json()
    return body


def test_follow_up_sends_earlier_turns_to_the_model(app: Flask, client: FlaskClient) -> None:
    first = _say(client, "what is 17 times 23")
    second = _say(client, "and times two", conversation_id=first["conversation_id"])
    assert second["conversation_id"] == first["conversation_id"]

    ctx = app.extensions["archon"].pipeline.get(second["task_id"])
    assert [m.role for m in ctx.messages] == ["system", "user", "assistant", "user"]
    assert ctx.messages[1].content == "what is 17 times 23"


def test_streamed_turns_are_saved_once(client: FlaskClient) -> None:
    task = _say(client, "ping", stream=True)
    url = f"/api/v1/chat/{task['task_id']}/stream"
    client.get(url).get_data()
    client.get(url).get_data()  # a replay must not save it again
    saved = client.get(f"/api/v1/conversations/{task['conversation_id']}").get_json()
    assert [m["role"] for m in saved["messages"]] == ["user", "assistant"]


def test_list_and_delete(client: FlaskClient) -> None:
    conversation_id = _say(client, "  hello\n  there ")["conversation_id"]
    listed = client.get("/api/v1/conversations").get_json()["conversations"]
    assert [(c["id"], c["title"]) for c in listed] == [(conversation_id, "hello there")]

    url = f"/api/v1/conversations/{conversation_id}"
    assert client.delete(url).status_code == 204
    assert client.delete(url).status_code == 404
    assert client.get(url).status_code == 404
    gone = client.post("/api/v1/chat", json={"message": "x", "conversation_id": conversation_id})
    assert gone.status_code == 404


def test_database_down_gives_503_without_leaking_the_url(
    settings: object, monkeypatch: object
) -> None:
    monkeypatch.setenv("ARCHON_HISTORY", "database")  # type: ignore[attr-defined]
    client = create_app(load_settings(env_file=None)).test_client()
    for response in (
        client.get("/api/v1/conversations"),
        client.post("/api/v1/chat", json={"message": "hi", "stream": True}),
    ):
        assert response.status_code == 503
        assert "dbpass-xyz" not in response.get_data(as_text=True)
    assert client.get("/api/v1/health").status_code == 200
