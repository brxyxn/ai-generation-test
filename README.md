# FastAPI Backend

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
make install          # pip install -e ".[dev]"
cp .env.example .env
```

## Common tasks

| Command       | What it does                                |
|---------------|---------------------------------------------|
| `make dev`    | Run the API with auto-reload on :8000       |
| `make test`   | Run the test suite                          |
| `make lint`   | Ruff lint + format check                    |
| `make format` | Auto-fix lint issues and format             |

Health check: `GET /api/v1/health` · Interactive docs (non-production): `/docs`

## Layout

```
app/
  main.py              # create_app() factory + ASGI `app`
  core/config.py       # Settings (env vars / .env)
  core/logging.py      # logging setup
  core/errors.py       # AppError hierarchy + exception handlers
  api/deps.py          # shared dependencies
  api/v1/router.py     # v1 router aggregation
  api/v1/endpoints/    # one module per resource
  schemas/             # Pydantic request/response models
tests/
```

Add a resource: create `app/api/v1/endpoints/<name>.py` with an `APIRouter`, then include it in `app/api/v1/router.py`.

## Docker

```bash
docker build -t fastapi-backend .
docker run --rm -p 8000:8000 --env-file .env fastapi-backend
```
