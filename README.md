# ModHub

Course search for the elective courses of each KMUTT department, starting with a
pilot in the Mathematics department.
Jira project: `SCRUM` on `chanutsunatho.atlassian.net`.

The agent rules and architecture rules live in [`AGENTS.md`](./AGENTS.md).
Read it before you open a pull request.

## Status

Early scaffolding. The repository holds the workflow docs, specs for Sprint 1
stories, and the agent skills. The runnable pieces (backend code, frontend
code, Docker Compose, CI, staging deploy) are not wired yet.

## Prerequisites

- Python 3.11+ with [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
- Node.js 20+ with npm
- Docker and Docker Compose
- Git
- An Atlassian account with access to the `SCRUM` Jira project (for agents that read stories through MCP)

## First-time setup

Run the two setup scripts from the repository root:

```bash
# 1. Install or refresh the agent skills (.agents/skills and .claude/skills).
bash setup_spec_skills.sh

# 2. Create the repository layout and the nested AGENTS.md files.
#    Keeps existing non-empty files unless FORCE=1.
bash setup_project.sh
```

`setup_project.sh` prints the suggested next commands when it finishes. Those
bootstrap the backend:

```bash
cd backend
uv init --bare
uv add fastapi uvicorn sqlalchemy alembic
uv add --dev pytest ruff
uv run alembic init migrations
```

Create the frontend separately with Vite before rerunning `setup_project.sh`
if you want it to generate the frontend folders:

```bash
npm create vite@latest frontend -- --template react-ts
```

## Daily commands

Once the backend and frontend are bootstrapped, these are the commands
`AGENTS.md` expects every change to pass.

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

Local stack (once `docker-compose.yml` lands):

```bash
docker compose up -d
```

## Working with agents

This repository is set up for agent-assisted spec-driven development.

- Claude Code reads `.claude/skills/` and `AGENTS.md`.
- Codex / Antigravity read `.agents/skills/` and `AGENTS.md`.
- Both skills must stay identical across the two folders. Run
  `setup_spec_skills.sh` after editing, and commit both copies together.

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

Tracked in `docs/adr/` once answered. The short list:

- Staging environment (SCRUM-14 asks for one, the architecture has a single VM).
- Scheduler concurrency with multiple API workers.
- Caddy or Nginx as the proxy.
- KMUTT SSO protocol (OIDC, SAML or CAS).
- Backup strategy for promo images on the Docker volume.
