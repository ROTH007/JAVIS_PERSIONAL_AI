from __future__ import annotations

import io

from flask.testing import FlaskClient


def _add(client: FlaskClient, **body: object) -> dict:  # type: ignore[type-arg]
    payload = {
        "title": "Main project",
        "content": "My main project is in D work",
        "category": "Project",
        **body,
    }
    res = client.post("/api/v1/knowledge", json=payload)
    assert res.status_code == 201, res.get_json()
    return res.get_json()  # type: ignore[no-any-return]


def test_add_detail_versions_history(client: FlaskClient) -> None:
    item = _add(client)
    assert item["trust_status"] == "User-provided"
    detail = client.get(f"/api/v1/knowledge/{item['id']}").get_json()
    assert detail["content"] == "My main project is in D work"
    assert detail["source"]["type"] == "user"
    res = client.patch(
        f"/api/v1/knowledge/{item['id']}",
        json={"content": "My main project is in E work", "reason": "moved"},
    )
    assert res.get_json()["current_version"] == 2
    versions = client.get(f"/api/v1/knowledge/{item['id']}/versions").get_json()["versions"]
    assert [v["version_no"] for v in versions] == [1, 2]
    history = client.get(f"/api/v1/knowledge/{item['id']}/verifications").get_json()
    assert [v["method"] for v in history["verifications"]] == ["initial", "edit"]


def test_governance_actions(client: FlaskClient) -> None:
    item = _add(client, source_type="document")
    queue = client.get("/api/v1/knowledge/review-queue").get_json()["items"]
    assert [i["id"] for i in queue] == [item["id"]]
    res = client.post(f"/api/v1/knowledge/{item['id']}/approve", json={"note": "ok"})
    assert res.get_json()["trust_status"] == "Trusted"
    assert client.post(f"/api/v1/knowledge/{item['id']}/approve").status_code == 400
    assert client.post(f"/api/v1/knowledge/{item['id']}/revalidate").status_code == 200
    assert (
        client.post(f"/api/v1/knowledge/{item['id']}/archive").get_json()["trust_status"]
        == "Archived"
    )
    assert (
        client.post(f"/api/v1/knowledge/{item['id']}/restore").get_json()["trust_status"]
        == "Pending"
    )
    assert (
        client.post(f"/api/v1/knowledge/{item['id']}/reject").get_json()["trust_status"]
        == "Rejected"
    )
    assert client.post("/api/v1/knowledge/expire-due").get_json() == {"expired": []}


def test_list_and_search(client: FlaskClient) -> None:
    _add(
        client,
        title="Flask",
        content="Flask blueprints group routes",
        category="Technical",
        source_type="project",
    )
    _add(client, title="Pending", content="Flask rumours", source_type="document")
    listed = client.get("/api/v1/knowledge?category=Technical").get_json()
    assert listed["mode"] == "list" and [i["title"] for i in listed["items"]] == ["Flask"]
    found = client.get("/api/v1/knowledge?q=flask blueprints").get_json()
    assert found["mode"] == "search" and found["results"][0]["title"] == "Flask"
    assert "Pending" not in [r["title"] for r in found["results"]]
    with_pending = client.get("/api/v1/knowledge?q=flask&trust=Pending").get_json()
    assert [r["title"] for r in with_pending["results"]] == ["Pending"]
    text_list = client.get("/api/v1/knowledge?q=rumours&mode=list").get_json()
    assert [i["title"] for i in text_list["items"]] == ["Pending"]


def test_validation_and_errors(client: FlaskClient) -> None:
    assert client.post("/api/v1/knowledge", json={"title": "x"}).status_code == 400
    assert (
        client.post(
            "/api/v1/knowledge", json={"title": "x", "content": "y", "category": "Gossip"}
        ).status_code
        == 400
    )
    assert client.get("/api/v1/knowledge?trust=Bogus").status_code == 400
    assert client.get("/api/v1/knowledge/missing").status_code == 404
    assert client.patch("/api/v1/knowledge/missing", json={"title": "x"}).status_code == 404
    assert client.get("/api/v1/knowledge/missing/versions").status_code == 404
    assert client.get("/api/v1/knowledge/missing/verifications").status_code == 404
    assert client.post("/api/v1/knowledge/missing/approve").status_code == 404


def test_upload(client: FlaskClient) -> None:
    data = {"file": (io.BytesIO(b"# Setup\n\nRun make dev."), "setup.md"), "category": "Technical"}
    res = client.post("/api/v1/knowledge/upload", data=data, content_type="multipart/form-data")
    assert res.status_code == 201
    item = res.get_json()["items"][0]
    assert item["trust_status"] == "Pending" and item["title"] == "setup.md"
    detail = client.get(f"/api/v1/knowledge/{item['id']}").get_json()
    assert detail["source"]["uri"] == "upload://setup.md" and detail["source"]["file_hash"]
    bad = {"file": (io.BytesIO(b"\x00"), "x.exe")}
    assert (
        client.post(
            "/api/v1/knowledge/upload", data=bad, content_type="multipart/form-data"
        ).status_code
        == 415
    )
    binary = {"file": (io.BytesIO(b"\xff\xfe\x00"), "x.txt")}
    assert (
        client.post(
            "/api/v1/knowledge/upload", data=binary, content_type="multipart/form-data"
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/v1/knowledge/upload", data={}, content_type="multipart/form-data"
        ).status_code
        == 400
    )


def test_chat_uses_trusted_knowledge(client: FlaskClient) -> None:
    _add(
        client,
        title="Coffee",
        content="Mr Stark drinks espresso every morning",
        category="User",
        source_type="project",
    )
    body = client.post("/api/v1/chat", json={"message": "what coffee every morning"}).get_json()
    assert [s["title"] for s in body["sources"]] == ["Coffee"]
    start = client.post("/api/v1/chat", json={"message": "espresso morning", "stream": True})
    stream = client.get(f"/api/v1/chat/{start.get_json()['task_id']}/stream")
    text = stream.get_data(as_text=True)
    assert (
        "event: sources" in text and "Coffee" in text and text.endswith("event: done\ndata: {}\n\n")
    )
