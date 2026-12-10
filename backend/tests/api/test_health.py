from __future__ import annotations

from flask.testing import FlaskClient


def test_health(client: FlaskClient) -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"


def test_system_status(client: FlaskClient) -> None:
    data = client.get("/api/v1/system/status").get_json()
    assert data["provider_override"] == "fake"
    assert data["providers"][0]["available"] is True


def test_stubs_return_501(client: FlaskClient) -> None:
    for path in (
        "/api/v1/knowledge",
        "/api/v1/memory",
        "/api/v1/approvals/pending",
        "/api/v1/audit",
    ):
        assert client.get(path).status_code == 501
