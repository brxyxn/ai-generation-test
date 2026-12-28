from fastapi.testclient import TestClient


def test_health_ok(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["environment"] == "local"


def test_docs_disabled_in_production() -> None:
    from app.core.config import Settings
    from app.main import create_app

    with TestClient(create_app(Settings(environment="production", _env_file=None))) as c:
        assert c.get("/docs").status_code == 404
        assert c.get("/api/v1/health").status_code == 200
