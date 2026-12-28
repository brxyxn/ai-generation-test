# Create and Retrieve Generations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `POST /generations` generates text with the mock provider, stores the generation, and returns it with an ID and status. `GET /generations/{generation_id}` returns a stored generation.

**Architecture:** A sync router calls `GenerationService`, which calls a sync `AIProvider` and saves one `Generation` row through the request's SQLAlchemy session. Provider failures are saved as `failed` generations. FastAPI runs the sync endpoint in its thread pool.

**Tech Stack:** Python 3.15, FastAPI, Pydantic 2, SQLAlchemy 2 (sync), Alembic, pytest, Ruff. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-28-create-generation-design.md` for Requirement A (Tasks 2 to 5), and section B of `ROADMAP.md` for Requirement B (Task 6)

## Global Constraints

- `prompt`: required, trimmed, then 1 to 10,000 characters.
- `max_tokens`: required, 1 to 1000 inclusive, no default.
- 200 and 201 bodies contain exactly `id`, `status`, `prompt`, `result`, `max_tokens`.
- IDs are `gen_` plus `uuid4().hex`.
- Invalid requests return 422 in FastAPI's default `{"detail": [...]}` shape and store nothing.
- `max_words`, `text` and `provider` are removed with no aliases.
- Services don't import FastAPI types, and they own the commit.
- Endpoints have no path prefix: `/health`, `/generations`, `/generations/{generation_id}`.
- Don't add authentication or new error codes.
- Work on a branch, `feat/create-generation`, not `master`. Run commands with `.venv` active.
- End each commit message with `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`.

## Review Focus

- A prompt with a broken Unicode character (`"\ud800"`) returns 422. Today it returns 500. (Task 2)
- `max_tokens: NaN` returns 422. Today it returns 500. (Task 2)
- `max_tokens: true` or `"5"` returns 422 instead of being converted to a number. (Task 4)
- A limit longer than the mock's text returns the full text, without padding or an error. (Task 4)
- An unexpected exception from a provider returns 500 and stores nothing. (Task 5)

---

### Task 1: Drop the `/api/v1` prefix

**Files:**
- Modify: `app/core/config.py`, `app/main.py`, `.env.example`, `README.md`, `CLAUDE.md`
- Test: `tests/modules/test_health.py`, `tests/modules/test_generation.py`

**Interfaces:**
- Produces: every route served from the root, and the OpenAPI schema at `/openapi.json`. The `api_v1_prefix` setting no longer exists.

- [ ] **Step 1: Update the tests**

In `test_health.py`, change both `/api/v1/health` paths to `/health`. In `test_generation.py`, set `URL = "/generations"`.

- [ ] **Step 2: Run them and see them fail**

Run: `make test`
Expected: the health and generation tests fail because the new paths return 404

- [ ] **Step 3: Remove the prefix**

Delete `api_v1_prefix` from `Settings` and `API_V1_PREFIX` from `.env.example`. In `create_app`, include routers without a prefix and set `openapi_url` to `"/openapi.json"`, still `None` when docs are disabled. A leftover `API_V1_PREFIX` in someone's `.env` is ignored, because `Settings` uses `extra="ignore"`.

- [ ] **Step 4: Update the docs**

Remove `/api/v1` from the paths in the `README.md` API table and from the health check line in `CLAUDE.md`.

- [ ] **Step 5: Run all tests and lint**

Run: `make test && make lint`
Expected: all pass

- [ ] **Step 6: Commit**

```bash
git add app/core/config.py app/main.py .env.example README.md CLAUDE.md tests/modules
git commit -m "refactor: serve the API without a path prefix"
```

---

### Task 2: Return 422 when invalid input can't be echoed back

FastAPI's 422 body repeats the invalid input. If that input can't be encoded as JSON, building the response raises and the client gets a 500.

**Files:**
- Modify: `app/shared/exceptions.py`
- Create: `tests/shared/__init__.py` (empty), `tests/shared/test_exceptions.py`

**Interfaces:**
- Produces: a `RequestValidationError` handler registered by `register_exception_handlers`. No later task calls it directly.

- [ ] **Step 1: Write the failing test**

```python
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
```

- [ ] **Step 2: Run it and see it fail**

Run: `pytest tests/shared/test_exceptions.py`
Expected: 2 failed, `assert 500 == 422`

- [ ] **Step 3: Add the handler in `register_exception_handlers`**

`async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse`. Return FastAPI's own `request_validation_exception_handler(request, exc)`. If that raises `ValueError` (which includes `UnicodeEncodeError`), return a 422 with the same `detail` list, leaving `input` out of each error. All other 422 responses stay unchanged.

- [ ] **Step 4: Run all tests and lint**

Run: `make test && make lint`
Expected: all pass

- [ ] **Step 5: Commit**

```bash
git add app/shared/exceptions.py tests/shared
git commit -m "fix: return 422 when invalid input cannot be encoded"
```

---

### Task 3: Add the generations table

**Files:**
- Create: `app/modules/generation/models.py`, `app/db/migrations/versions/<revision>_create_generations_table.py` (generated)
- Modify: `app/db/migrations/env.py`
- Test: `tests/db/test_migrations.py` (existing, unchanged)

**Interfaces:**
- Produces: `Generation(Base)` in `app.modules.generation.models`, with the columns below.

- [ ] **Step 1: Create the `Generation` model**

Table name: `generations`.

| Column | Type | Null |
|---|---|---|
| `id` | `String(36)`, primary key | No |
| `status` | `String(20)` | No |
| `prompt` | `Text` | No |
| `result` | `Text` | Yes |
| `max_tokens` | `Integer` | No |
| `created_at` | `DateTime(timezone=True)`, Python default `datetime.now(UTC)` | No |

- [ ] **Step 2: Register the model in `env.py`**

Replace the "Import each module's models here" example with a real import, and keep the first line of that comment:

```python
from app.modules.generation import models as generation_models  # noqa: F401
```

- [ ] **Step 3: Run the migration test and see it fail**

Run: `pytest tests/db/test_migrations.py`
Expected: FAIL, because the `generations` table has no migration

- [ ] **Step 4: Generate the migration**

Run: `make migrate && make migration m="create generations table" && make format`
Expected: a new file whose `upgrade` creates only `generations` and whose `downgrade` drops it

- [ ] **Step 5: Run all tests and lint**

Run: `make migrate && make test && make lint`
Expected: all pass

- [ ] **Step 6: Commit**

```bash
git add app/modules/generation/models.py app/db/migrations
git commit -m "feat: add generations table"
```

---

### Task 4: Switch the endpoint to the new contract and store results

**Files:**
- Modify: `providers.py`, `schemas.py`, `service.py`, `dependencies.py` and `router.py` in `app/modules/generation/`
- Modify: `README.md`, `CLAUDE.md`
- Test: `tests/modules/test_generation.py` (replace its contents)

**Interfaces:**
- Consumes: `Generation` from Task 3, and `SessionDep` from `app.db.session`.
- Produces:
  - `AIProvider.generate(self, prompt: str, max_tokens: int) -> str` (sync)
  - `GenerationService(provider: AIProvider, session: Session)`
  - `GenerationService.create(self, request: GenerationRequest) -> Generation`
  - `get_ai_provider`, unchanged, as the override point for tests

- [ ] **Step 1: Replace the tests**

```python
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.generation.models import Generation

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


@pytest.mark.parametrize("max_tokens", [1, 1000])
def test_max_tokens_limits_are_inclusive(client: TestClient, max_tokens: int) -> None:
    resp = client.post(URL, json={"prompt": "hi", "max_tokens": max_tokens})
    assert resp.status_code == 201
    assert 1 <= len(resp.json()["result"].split()) <= max_tokens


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
```

- [ ] **Step 2: Run them and see them fail**

Run: `pytest tests/modules/test_generation.py`
Expected: FAIL; the first test reports `assert 200 == 201`

- [ ] **Step 3: Make the provider sync**

In `providers.py`, make both `generate` methods `def` and rename `max_words` to `max_tokens`. Remove `name`, which nothing uses any more. Keep the mock's algorithm, and say in its docstring that one whitespace-separated word counts as one token.

- [ ] **Step 4: Update the schemas**

- `GenerationRequest`: keep `prompt` as it is; replace `max_words` with a required `max_tokens: int`, with `ge=1`, `le=1000` and `strict=True`.
- `GenerationResponse`: `id: str`, `status: Literal["completed", "failed"]`, `prompt: str`, `result: str | None`, `max_tokens: int`, with `from_attributes=True`.

- [ ] **Step 5: Update the service, dependency and router**

- `GenerationService.create` replaces `generate`. It calls the provider, then adds and commits one `Generation` with status `completed`. Touch the session only after the provider returns, so no database connection is held while generating.
- `get_generation_service` also takes `session: SessionDep`.
- `create_generation` becomes `def`, returns 201, and keeps `response_model=GenerationResponse`.

- [ ] **Step 6: Update the docs**

- `README.md`, API table: ``Generate and store text from `{"prompt": "...", "max_tokens": 100}` ``
- `CLAUDE.md`, "Modules only contain the files they need": keep the `health` example and remove the claim that `generation` is stateless.
- `CLAUDE.md`, "App wiring": replace "AI providers are async." with "AI providers are sync too; revisit this when a real one is added." Remove "No module has models yet, so there are no migrations."

- [ ] **Step 7: Run all tests and lint**

Run: `make test && make lint`
Expected: all pass

- [ ] **Step 8: Commit**

```bash
git add app/modules/generation tests/modules/test_generation.py README.md CLAUDE.md
git commit -m "feat: store generations and return them with an ID"
```

---

### Task 5: Store provider failures

**Files:**
- Modify: `app/modules/generation/providers.py`, `app/modules/generation/service.py`, `CLAUDE.md`, `ROADMAP.md`
- Test: `tests/modules/test_generation.py`

**Interfaces:**
- Consumes: `GenerationService.create` and `get_ai_provider` from Task 4.
- Produces: `class ProviderError(Exception)` in `app.modules.generation.providers`.

- [ ] **Step 1: Add the failing tests**

Import `get_ai_provider` and `ProviderError`, then add:

```python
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
```

- [ ] **Step 2: Run them and see them fail**

Run: `pytest tests/modules/test_generation.py`
Expected: an import error, because `ProviderError` doesn't exist

- [ ] **Step 3: Implement the failure path**

Add `ProviderError`, with a docstring saying providers raise it when generation fails. In `create`, catch only `ProviderError`, log it with `logger.exception` and the generation ID but not the prompt, and save the row with status `failed` and `result=None`.

- [ ] **Step 4: Update the docs**

- `CLAUDE.md`, the `AIProvider` rule: add "Providers raise `ProviderError` when generation fails; the service stores it as a `failed` generation."
- `ROADMAP.md`: set Requirement A's status to `Done`.

- [ ] **Step 5: Run all tests and lint**

Run: `make test && make lint`
Expected: all pass

- [ ] **Step 6: Check the running app**

Run `make migrate` and `make dev`, then in another terminal:

```bash
curl -i localhost:8000/generations -H 'Content-Type: application/json' \
  -d '{"prompt": "Explain what dependency injection is.", "max_tokens": 200}'
```

Expected: `201 Created`, with `"status":"completed"` and an ID starting with `gen_`. Stop the server afterwards.

- [ ] **Step 7: Commit**

```bash
git add app/modules/generation tests/modules/test_generation.py CLAUDE.md ROADMAP.md
git commit -m "feat: store failed generations"
```

---

### Task 6: Retrieve a generation

**Files:**
- Modify: `app/modules/generation/service.py`, `app/modules/generation/router.py`, `README.md`, `ROADMAP.md`
- Test: `tests/modules/test_generation.py`

**Interfaces:**
- Consumes: `Generation`, `GenerationResponse` and `GenerationServiceDep` from Tasks 3 and 4, `FailingProvider` from Task 5's tests, and `NotFoundError` from `app.shared.exceptions`.
- Produces: `GenerationService.get(self, generation_id: str) -> Generation`, which raises `NotFoundError("Generation not found")`.

- [ ] **Step 1: Add the failing tests**

```python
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
```

- [ ] **Step 2: Run them and see them fail**

Run: `pytest tests/modules/test_generation.py`
Expected: 4 failed, because the route doesn't exist

- [ ] **Step 3: Implement the lookup**

Add `GenerationService.get`, which looks the row up by primary key. Add `def get_generation(generation_id: str, service: GenerationServiceDep) -> Generation` to the router at `GET /{generation_id}`, with `response_model=GenerationResponse`.

- [ ] **Step 4: Update the docs**

- `README.md`, API table: add `GET /generations/{generation_id}` with the description "Get a stored generation".
- `ROADMAP.md`: set Requirement B's status to `Done`.

- [ ] **Step 5: Run all tests and lint**

Run: `make test && make lint`
Expected: all pass

- [ ] **Step 6: Commit**

```bash
git add app/modules/generation tests/modules/test_generation.py README.md ROADMAP.md
git commit -m "feat: add endpoint to retrieve a generation"
```
