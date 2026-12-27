# API image (SCRUM-14 T11). Build context is the repository root:
#   docker build -f backend/Dockerfile .
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /usr/local/bin/uv

# uv uses the image's Python and keeps no download cache in the image.
# Logs go straight to `docker compose logs`.
ENV UV_PYTHON_DOWNLOADS=never \
    UV_NO_CACHE=1 \
    UV_COMPILE_BYTECODE=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Dependencies first, so a code change does not reinstall them. No dev tools in the image.
COPY backend/pyproject.toml backend/uv.lock backend/.python-version ./
RUN uv sync --locked --no-dev --no-install-project

COPY backend/alembic.ini ./
COPY backend/migrations ./migrations
COPY backend/app ./app
# The demo courses of `python -m app.seed`, which refuses to run in production.
COPY backend/seed ./seed

RUN useradd --system --uid 10001 modhub
USER modhub

EXPOSE 8000
# Apply migrations, then serve. exec makes uvicorn PID 1, so `docker compose stop` ends it cleanly.
CMD ["sh", "-c", "python -m app.migrate && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
