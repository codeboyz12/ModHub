# ModHub

Course search for the elective courses of each KMUTT department, starting with a
pilot in the Mathematics department.
Jira project: `SCRUM` on `chanutsunatho.atlassian.net`.

The agent rules and architecture rules live in [`AGENTS.md`](./AGENTS.md).
Read it before you open a pull request.

## Status

Sprint 1 in progress. The backend (FastAPI), the frontend (React), CI, the
local Docker stack and the staging deploy (Render) are in place.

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
- Add the test accounts and demo courses: `docker compose exec api python -m app.seed`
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
uv run python -m app.seed       # test accounts and demo courses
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

### Demo data

`app.seed` adds the test accounts, 30 Mathematics courses with 2 sections each, and invented
instructors and students. Only the test accounts can sign in. It refuses to run when `APP_ENV=production`.

Running it again changes nothing, unless someone edited a demo course or section in the database:
**the seed overwrites that edit with the values of `backend/seed/courses_mth.csv`**.
Other courses and existing users stay as they are.

### Import courses from a CSV file

From `backend/`, after `app.migrate`:

```bash
uv run python -m app.sync courses.csv
# Courses: 30 inserted, 0 updated, 0 skipped
# Sections: 60 inserted, 0 updated, 0 skipped
```

- The file has one row per section. The columns and their rules are in
  [`specs/S1/SCRUM-19/design.md`](./specs/S1/SCRUM-19/design.md) §3, "CSV format".
- Every `instructor_id` in the file must be the login id of an instructor who is already in the database.
- "Skipped" means already the same. Running the same file again changes nothing.
- An empty `name_en`, `detail`, `programmes` or `instructor_id` clears the stored value.
  Courses and sections that are not in the file stay.
- If the file is wrong, the command prints the first bad row, exits with code 1 and writes nothing.
- The command writes to the database in `DATABASE_URL`, whatever `APP_ENV` is.

## Staging

Every push to `main` deploys to staging on Render once every CI job has passed
(job `deploy-staging`, ADR 0004). The URL is in the job summary and on the
GitHub `staging` environment. Staging is public, uses mock login and holds seed
data only: never put real student data there.

- The free services sleep after 15 idle minutes. The first request then takes
  about a minute.
- The job fails if staging does not serve the new commit within 20 minutes.
  Check the deploy logs of both services on Render.

One-time setup, done by a person (the CI job cannot do it):

1. Neon (Free): project `modhub-staging`, region AWS Singapore
   (`aws-ap-southeast-1`), Postgres 17, database `modhub`. Copy the direct
   (not pooled) connection string.
2. Render web service `modhub-api-staging`: Docker runtime, this repository,
   branch `main`, region Singapore, instance Free, Dockerfile path
   `backend/Dockerfile`, Docker build context `.`, health check path
   `/api/health`, auto-deploy off. Environment:
   - `DATABASE_URL`: the Neon string with `postgresql://` changed to
     `postgresql+psycopg://`. Keep its `sslmode=require` part.
   - `APP_ENV=staging`, `LOG_LEVEL=INFO`, `PORT=8000`
3. Render web service `modhub-staging`: same settings, Dockerfile path
   `proxy/Dockerfile`, health check path `/`. Environment:
   - `API_UPSTREAM=https://modhub-api-staging.onrender.com` (the api's URL)
   - `PORT=8080`
4. Copy the deploy hook of each service (Settings → Deploy Hook).
5. GitHub → Settings → Environments → `staging`: allow the `main` branch only,
   then add the secrets `RENDER_DEPLOY_HOOK_API` and `RENDER_DEPLOY_HOOK_PROXY`
   and the variable `STAGING_URL` (`https://modhub-staging.onrender.com`).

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
   `specs/S<n>/<KEY>/requirements.md`. Approved by Product Owner, developer, tester.
2. **Gate 2 — Design.** `spec-design <SCRUM-KEY>` drafts `design.md` and
   `tasks.md`. Approved by the backend owner, the frontend owner and the
   tester by merging the specification pull request.
3. **Gate 3 — Implementation.** One task from `tasks.md` becomes one pull
   request. Approved before merge.

No design while a blocking question is open. No code before Gate 2.

## Repository map

- `specs/S<n>/<SCRUM-KEY>/` — requirements, design, tasks for one Jira story, in the
  folder of the sprint it was planned for (the rule is in `AGENTS.md`)
- `docs/api/openapi.yaml` — the API contract shared by backend and frontend
- `docs/adr/` — Architecture Decision Records
- `docs/agent_workflows/` — guides for the three gates
- `backend/app/<feature>/` — one folder per feature (`api`, `service`, `repository`)
- `backend/app/shared/` — config, db, errors, embedding, text helpers, scheduler
- `frontend/src/features/<feature>/` — one folder per feature
- `tests/acceptance/<SCRUM-KEY>/` — acceptance tests, owned by the tester
- `.agents/skills/`, `.claude/skills/` — agent skills (identical copies)

## Decisions still open

Tracked in `docs/adr/` once answered (the proxy is Caddy, ADR 0003; staging is
Render with Neon, ADR 0004). The short list:

- Scheduler concurrency with multiple API workers.
- KMUTT SSO protocol (OIDC, SAML or CAS).
- Backup strategy for promo images on the Docker volume.
