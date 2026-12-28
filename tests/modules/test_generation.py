import pytest
from fastapi.testclient import TestClient

URL = "/api/v1/generations"


def test_generation_is_deterministic(client: TestClient) -> None:
    resp = client.post(URL, json={"prompt": "Write a haiku", "max_words": 8})
    assert resp.status_code == 200
    # Exact text on purpose: it must not vary between runs, processes or Python versions.
    assert resp.json() == {
        "text": "[mock:75cc44df] A simple example often explains more than",
        "provider": "mock",
    }


def test_different_prompts_give_different_text(client: TestClient) -> None:
    first, second = (client.post(URL, json={"prompt": p}).json()["text"] for p in ("a", "b"))
    assert first != second


@pytest.mark.parametrize(
    "body", [{}, {"prompt": "   "}, {"prompt": "x" * 10_001}, {"prompt": "hi", "max_words": 0}]
)
def test_invalid_requests_are_rejected(client: TestClient, body: dict) -> None:
    assert client.post(URL, json=body).status_code == 422
