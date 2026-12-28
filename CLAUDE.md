# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Foundation for an **AI Text Generation Platform** built on FastAPI. The core flow: accept a prompt, return a generated response. No real cloud AI provider is connected. Generation goes through a **Mock AI Provider** that must be **deterministic** (the same prompt and parameters always give the same output), so tests can assert exact responses. The project is small for now but should be built as if the API will grow: keep domains isolated and modular.

## Commands

Python 3.15 everywhere: local development (plain `venv` + `pip`, no `uv`), the Docker image, and `requires-python`.

```bash
python3 -m venv .venv && source .venv/bin/activate
make install                      # pip install -e ".[dev]"
cp .env.example .env
make migrate                      # alembic upgrade head
make migration m="add orders"     # autogenerate a migration from model changes
make dev                          # uvicorn app.main:app --reload  (:8000)
make test                         # pytest
make lint                         # ruff check + ruff format --check
make format                       # ruff --fix + ruff format

pytest tests/modules/test_health.py                    # one file
pytest tests/modules/test_health.py::test_health_ok    # one test
pytest -k health                                   # by keyword
```

Health check: `GET /health`. Docs at `/docs` (disabled when `ENVIRONMENT=production`).

## Architecture

### Layout (modular, domain-isolated)

```
app/
├── core/        # global config (Pydantic BaseSettings), logging
├── db/          # session setup (session.py), declarative base (base.py), Alembic migrations
├── shared/      # truly generic utilities: base exceptions (later: pagination)
├── modules/     # isolated business domains, one package each
│   └── <domain>/
│       ├── router.py        # HTTP endpoints & status codes only
│       ├── schemas.py       # Pydantic request/response contracts
│       ├── models.py        # SQLAlchemy models
│       ├── service.py       # business logic & orchestration
│       ├── repository.py    # pure DB queries (add only when queries get complex)
│       └── dependencies.py  # domain-specific Depends()
└── main.py      # app factory, lifespan, router registration
```

Modules only contain the files they need: `health` is just a router and schemas.

Layering rules:
- `router → service → repository/models`. Routers hold no business logic. Services don't import FastAPI request/response types.
- A module must not import another module's internals (models, repository). If domains need to interact, go through the other module's service or move the shared piece into `shared/`.
- `shared/` and `core/` never import from `modules/`. In `db/`, only `migrations/env.py` may, to register models.
- Services and routers depend on the `AIProvider` protocol (`modules/generation/providers.py`), never on a concrete provider. To add one, implement the protocol, extend the `ai_provider` setting's `Literal`, and add a case to `get_ai_provider`. Providers raise `ProviderError` when generation fails; the service stores it as a `failed` generation.
- Errors: raise an `AppError` subclass from `shared/exceptions.py`, not `HTTPException`. Handlers render them as `{"error": {"code", "message"}}`. Request validation errors keep FastAPI's default 422 shape.

### Adding a module

1. Create `app/modules/<domain>/` and add its router to `ROUTERS` in `app/main.py`.
2. If it has models, import them in `app/db/migrations/env.py` (otherwise autogenerate doesn't see the tables), then run `make migration`. `tests/db/test_migrations.py` fails if models and migrations drift apart.

### App wiring

- `create_app(settings)` in `app/main.py` is the factory; the module-level `app` is for uvicorn. Per-app resources (`settings`, `engine`) live on `app.state`, and dependencies read them from the request.
- In request code use `SettingsDep`, not `get_settings()`. The latter returns process-wide settings and ignores what was passed to `create_app`.
- List-valued env vars such as `CORS_ORIGINS` are JSON.
- The database is sync SQLAlchemy, so endpoints and dependencies that use `SessionDep` must be `def`, not `async def`; otherwise they block the event loop. AI providers are sync too; revisit this when a real one is added. Services own the commit.

The API has no authentication, by decision; don't add it unless asked.

### Tests

`tests/conftest.py` provides `settings` (ignores `.env`, temporary SQLite file), `app` and `client`. Swap dependencies with `app.dependency_overrides`. For different settings, build `Settings(...)` and call `create_app` directly.
