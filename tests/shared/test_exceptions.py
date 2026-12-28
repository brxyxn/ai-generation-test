from typing import Annotated

import pytest
from fastapi import Body, FastAPI
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    "body", [rb'{"text": "\ud800", "number": 1}', b'{"text": "hi", "number": NaN}']
)
def test_unencodable_input_returns_422(app: FastAPI, body: bytes) -> None:
    @app.post("/echo")
    def echo(text: Annotated[str, Body(min_length=1)], number: Annotated[int, Body()]) -> None: ...

    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post("/echo", content=body, headers={"Content-Type": "application/json"})
    assert resp.status_code == 422
    assert "input" not in resp.json()["detail"][0]
