# ModHub

Course search for the elective courses of each KMUTT department, starting with a
pilot in the Mathematics department.
Jira project: `SCRUM` on `chanutsunatho.atlassian.net`.

The agent rules and architecture rules live in [`AGENTS.md`](./AGENTS.md).
Read it before you open a pull request.

## Status

Sprint 1 in progress. The backend (FastAPI), the frontend (React), CI and the
local Docker stack are in place. The staging deploy is SCRUM-14 T12.

## Prerequisites

- Docker with Compose v2: enough to run the whole stack
- For hot reload and the daily commands: Python 3.12 with [uv](https://docs.astral.sh/uv/),
  and Node.js 24 with npm (`frontend/.nvmrc`)
- Git
- An Atlassian account with access to the `SCRUM` Jira project (for agents that read stories through MCP)

## Run locally

### Whole stack in Docker

```bash
docker compose up -d            # the first run builds the images
```

- App: http://localhost:8080. Health check: http://localhost:8080/api/health
- The API applies the database migrations each time it starts.
- After a code change: `docker compose up -d --build`
- Stop: `docker compose down`. Also delete the database: `docker compose down -v`
- Every setting has a dev default. To change a port or password, copy
  `.env.example` to `.env` and edit it.

### Hot reload

The database runs in Docker, and the backend and frontend run on your machine.

```bash
docker compose up -d db         # PostgreSQL on 127.0.0.1:5432

cd backend
uv sync
uv run python -m app.migrate
uv run python -m app.seed       # test accounts, safe to run again
uv run uvicorn app.main:app --reload    # http://localhost:8000/api/health

cd frontend                     # a second terminal, from the repository root
npm ci
npm run dev                     # http://localhost:5173, /api goes to port 8000
```

The backend reads `DATABASE_URL` from the environment, not from `.env`. Its default,
`postgresql+psycopg://modhub:modhub@127.0.0.1:5432/modhub`, matches the compose defaults.
If `.env` changes `DB_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD` or `POSTGRES_DB`, set
`DATABASE_URL` to match before you run the backend, for example with `DB_PORT=55432`:

```bash
export DATABASE_URL=postgresql+psycopg://modhub:modhub@127.0.0.1:55432/modhub
```

Write `127.0.0.1`, not `localhost`: on Windows, `localhost` adds about 2 seconds to each connection.

`npm run dev:mock` runs the frontend against Mock Service Worker, without the backend.

## Daily commands

These are the commands `AGENTS.md` expects every change to pass.

Backend, from `backend/`:

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run pytest
PYTHONPATH=. uv run pytest ../tests/acceptance
```

Frontend, from `frontend/`:

```bash
npm ci
npm run lint
npm run typecheck
npm run test
npm run build
```

## Working with agents

This repository is set up for agent-assisted spec-driven development.

- Claude Code reads `.claude/skills/` and `AGENTS.md`.
- Codex / Antigravity read `.agents/skills/` and `AGENTS.md`.
- Both skills must stay identical across the two folders. Run
  `bash setup_spec_skills.sh` to install them, and again after editing; commit both copies together.

The three workflow gates:

1. **Gate 1 — Requirements.** `spec-requirements <SCRUM-KEY>` drafts
   `specs/<KEY>/requirements.md`. Approved by Product Owner, developer, tester.
2. **Gate 2 — Design.** `spec-design <SCRUM-KEY>` drafts `design.md` and
   `tasks.md`. Approved by the backend owner, the frontend owner and the
   tester by merging the specification pull request.
3. **Gate 3 — Implementation.** One task from `tasks.md` becomes one pull
   request. Approved before merge.

No design while a blocking question is open. No code before Gate 2.

## Repository map

- `specs/<SCRUM-KEY>/` — requirements, design, tasks for one Jira story
- `docs/api/openapi.yaml` — the API contract shared by backend and frontend
- `docs/adr/` — Architecture Decision Records
- `docs/agent_workflows/` — guides for the three gates
- `backend/app/<feature>/` — one folder per feature (`api`, `service`, `repository`)
- `backend/app/shared/` — config, db, errors, embedding, text helpers, scheduler
- `frontend/src/features/<feature>/` — one folder per feature
- `tests/acceptance/<SCRUM-KEY>/` — acceptance tests, owned by the tester
- `.agents/skills/`, `.claude/skills/` — agent skills (identical copies)

## Decisions still open

Tracked in `docs/adr/` once answered (the proxy is Caddy, ADR 0003). The short list:

- Staging environment (SCRUM-14 asks for one, the architecture has a single VM).
- Scheduler concurrency with multiple API workers.
- KMUTT SSO protocol (OIDC, SAML or CAS).
- Backup strategy for promo images on the Docker volume.
