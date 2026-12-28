from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_health_ok(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["environment"] == "local"


def test_production_app_hides_docs_and_reports_its_environment(settings: Settings) -> None:
    production = settings.model_copy(update={"environment": "production"})
    with TestClient(create_app(production)) as c:
        assert c.get("/docs").status_code == 404
        assert c.get("/api/v1/health").json()["environment"] == "production"
