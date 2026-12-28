# AI Text Generation Platform

FastAPI backend that accepts a prompt and returns generated text. Responses come from a deterministic mock provider; no real AI service is connected.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
make install          # pip install -e ".[dev]"
cp .env.example .env
make migrate          # create the database tables
```

## Common tasks

| Command       | What it does                                |
|---------------|---------------------------------------------|
| `make dev`    | Run the API with auto-reload on :8000       |
| `make migrate` | Apply database migrations                  |
| `make migration m="..."` | Generate a migration from model changes |
| `make test`   | Run the test suite                          |
| `make lint`   | Ruff lint + format check                    |
| `make format` | Auto-fix lint issues and format             |

## API

| Endpoint                           | Description                                                         |
|------------------------------------|---------------------------------------------------------------------|
| `GET /health`                      | Health check                                                        |
| `POST /generations`                | Generate and store text from `{"prompt": "...", "max_tokens": 100}` |
| `GET /generations/{generation_id}` | Get a stored generation                                             |

Interactive docs are at `/docs` outside production.

## Layout

```
app/
  main.py      # create_app() factory + router registration
  core/        # settings, logging
  db/          # session, declarative base, Alembic migrations
  shared/      # exceptions and other generic utilities
  modules/     # one package per domain: health, generation
tests/
```

## Docker

```bash
docker build -t fastapi-backend .
docker run --rm -p 8000:8000 --env-file .env fastapi-backend
```

The container doesn't run migrations on startup. Run `alembic upgrade head` in it, and use a persistent `DATABASE_URL`: the default SQLite file disappears with the container.
