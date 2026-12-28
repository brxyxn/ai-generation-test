import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.generation.dependencies import get_ai_provider
from app.modules.generation.models import Generation
from app.modules.generation.providers import ProviderError

URL = "/generations"


def count_generations(app: FastAPI) -> int:
    with Session(app.state.engine) as session:
        return session.scalar(select(func.count()).select_from(Generation))


def test_generation_is_returned_and_stored(app: FastAPI, client: TestClient) -> None:
    resp = client.post(URL, json={"prompt": "  Write a haiku\n", "max_tokens": 8})
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"].startswith("gen_")
    # Exact text on purpose: it must not vary between runs, processes or Python versions.
    assert body == {
        "id": body["id"],
        "status": "completed",
        "prompt": "Write a haiku",
        "result": "[mock:75cc44df] A simple example often explains more than",
        "max_tokens": 8,
    }
    with Session(app.state.engine) as session:
        stored = session.get(Generation, body["id"])
        assert {field: getattr(stored, field) for field in body} == body
        assert stored.created_at is not None


def test_same_input_gives_same_result_with_new_id(client: TestClient) -> None:
    payload = {"prompt": "Write a haiku", "max_tokens": 50}
    first, second = (client.post(URL, json=payload).json() for _ in range(2))
    assert first["result"] == second["result"]
    assert first["id"] != second["id"]


def test_different_prompts_give_different_results(client: TestClient) -> None:
    first, second = (
        client.post(URL, json={"prompt": p, "max_tokens": 50}).json()["result"] for p in ("a", "b")
    )
    assert first != second


def test_max_tokens_limits_are_inclusive(client: TestClient) -> None:
    shortest, longest = (
        client.post(URL, json={"prompt": "hi", "max_tokens": n}) for n in (1, 1000)
    )
    assert shortest.status_code == longest.status_code == 201
    assert shortest.json()["result"] == "[mock:8f434346]"
    # The mock's whole text: a limit longer than it neither pads nor cuts.
    assert longest.json()["result"] == (
        "[mock:8f434346] In short, consistency tends to beat intensity over time. "
        "Breaking the problem into steps keeps it manageable. "
        "Breaking the problem into steps keeps it manageable. "
        "Feedback from real use is the best guide for what to change."
    )


@pytest.mark.parametrize(
    "body",
    [
        {"max_tokens": 5},
        {"prompt": "", "max_tokens": 5},
        {"prompt": " \n\t", "max_tokens": 5},
        {"prompt": "x" * 10_001, "max_tokens": 5},
        {"prompt": "hi"},
        {"prompt": "hi", "max_tokens": 0},
        {"prompt": "hi", "max_tokens": 1001},
        {"prompt": "hi", "max_tokens": True},
        {"prompt": "hi", "max_tokens": "5"},
    ],
)
def test_invalid_requests_are_rejected_and_not_stored(
    app: FastAPI, client: TestClient, body: dict
) -> None:
    assert client.post(URL, json=body).status_code == 422
    assert count_generations(app) == 0


class FailingProvider:
    def __init__(self, error: Exception) -> None:
        self._error = error

    def generate(self, prompt: str, max_tokens: int) -> str:
        raise self._error


def test_provider_failure_is_stored(app: FastAPI, client: TestClient) -> None:
    app.dependency_overrides[get_ai_provider] = lambda: FailingProvider(ProviderError("down"))
    resp = client.post(URL, json={"prompt": "hi", "max_tokens": 5})
    assert resp.status_code == 201
    body = resp.json()
    assert body == {
        "id": body["id"],
        "status": "failed",
        "prompt": "hi",
        "result": None,
        "max_tokens": 5,
    }
    with Session(app.state.engine) as session:
        stored = session.get(Generation, body["id"])
        assert {field: getattr(stored, field) for field in body} == body


def test_unexpected_error_returns_500_and_is_not_stored(app: FastAPI) -> None:
    app.dependency_overrides[get_ai_provider] = lambda: FailingProvider(RuntimeError("bug"))
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post(URL, json={"prompt": "hi", "max_tokens": 5})
    assert resp.status_code == 500
    assert count_generations(app) == 0


def test_stored_generation_is_retrieved(client: TestClient) -> None:
    created = client.post(URL, json={"prompt": "Write a haiku", "max_tokens": 8}).json()
    resp = client.get(f"{URL}/{created['id']}")
    assert resp.status_code == 200
    assert resp.json() == created


def test_failed_generation_is_retrieved(app: FastAPI, client: TestClient) -> None:
    app.dependency_overrides[get_ai_provider] = lambda: FailingProvider(ProviderError("down"))
    created = client.post(URL, json={"prompt": "hi", "max_tokens": 5}).json()
    resp = client.get(f"{URL}/{created['id']}")
    assert resp.status_code == 200
    assert resp.json() == created
    assert resp.json()["status"] == "failed"


@pytest.mark.parametrize("generation_id", [f"gen_{'0' * 32}", "not-an-id"])
def test_unknown_generation_returns_404(client: TestClient, generation_id: str) -> None:
    resp = client.get(f"{URL}/{generation_id}")
    assert resp.status_code == 404
    assert resp.json() == {"error": {"code": "not_found", "message": "Generation not found"}}


def test_database_error_does_not_log_the_prompt(
    app: FastAPI, caplog: pytest.LogCaptureFixture
) -> None:
    Generation.__table__.drop(app.state.engine)
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post(URL, json={"prompt": "private text", "max_tokens": 5})
    assert resp.status_code == 500
    assert "no such table" in caplog.text
    assert "private text" not in caplog.text
