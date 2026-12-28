FROM python:3.15-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md alembic.ini ./
COPY app ./app
RUN pip install .

# appuser owns the workdir so the default SQLite database can be created there.
RUN useradd --create-home appuser && chown appuser /app
USER appuser

EXPOSE 8000
# Apply migrations first; the server doesn't start if they fail. `exec` lets uvicorn get stop signals.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
