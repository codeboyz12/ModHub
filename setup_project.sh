#!/usr/bin/env bash
# Sets up the SE Platform repository structure and the AGENTS.md files.
# Run from the repository root, AFTER creating the frontend with:
#   npm create vite@latest frontend -- --template react-ts
# Existing non empty files are kept unless you run: FORCE=1 bash setup_project.sh
set -euo pipefail

if [ ! -d .git ]; then
  echo "Run this from the repository root (no .git folder here)." >&2
  exit 1
fi

write() { # write <path>: content from stdin; keeps existing non empty files
  if [ -s "$1" ] && [ "${FORCE:-0}" != "1" ]; then
    echo "kept     $1"
    cat > /dev/null
  else
    cat > "$1"
    echo "written  $1"
  fi
}

# ---------------------------------------------------------------- folders
mkdir -p .github/workflows docs/adr docs/api docs/agent_workflows specs \
  backend/app/shared backend/tests/unit backend/tests/integration \
  tests/acceptance

FEATURES="courses search wishlist reviews instructor auth sync admin"
for f in $FEATURES; do
  mkdir -p "backend/app/$f"
  for m in __init__ api service repository schemas models; do
    touch "backend/app/$f/$m.py"
  done
done

touch backend/app/__init__.py backend/app/main.py
for m in __init__ config db errors embedding thai_text review_guard scheduler; do
  touch "backend/app/shared/$m.py"
done

touch .github/CODEOWNERS .github/pull_request_template.md docs/api/openapi.yaml \
  docs/agent_workflows/implement.md \
  docs/adr/.gitkeep specs/.gitkeep tests/acceptance/.gitkeep \
  backend/tests/unit/.gitkeep backend/tests/integration/.gitkeep

if [ -f frontend/package.json ]; then
  mkdir -p frontend/src/shared/api frontend/src/routes
  for f in search course_detail wishlist timetable instructor_studio; do
    mkdir -p "frontend/src/features/$f"
    touch "frontend/src/features/$f/index.ts" "frontend/src/features/$f/api.ts"
  done
else
  echo "note     frontend/package.json not found: create the frontend with Vite first, then run this again" >&2
  mkdir -p frontend
fi

# ---------------------------------------------------------------- AGENTS.md files
write AGENTS.md <<'AGENTS_EOF'
# AGENTS.md

Rules for every coding agent in this repository (Claude Code, Codex, Antigravity and others).
The agent drafts. A person owns every change: if the author cannot explain a line, it does not merge.

Project: course search for the elective courses of each department, opened by its own instructors. The pilot is the Mathematics department. General Education (GenEd) and Language (LNG) courses are out of scope. Jira project `SCRUM`.

## Commands
- Backend, from `backend/`, uv only: `uv sync`, `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
- Frontend, from `frontend/`, npm only: `npm ci`, `npm run lint`, `npm run typecheck`, `npm run test`, `npm run build`
- Acceptance tests, from `backend/`: `uv run pytest ../tests/acceptance`
- Local stack: `docker compose up -d`
- Run every check for the area you changed before saying a task is done.

## System
- Browser → proxy on port 443 (Caddy or Nginx, see `docs/adr/`) → serves the React build and forwards `/api/*` to FastAPI.
- FastAPI → PostgreSQL with pgvector and pg_trgm. Promo images live in a Docker volume.
- External: KMUTT SSO for login (protocol not decided), Registrar API or CSV export synced daily.
- Deployment: one VM, Docker Compose with three containers (proxy, api, db). GitHub Actions deploys over SSH.

## Repository map
- `specs/S<n>/<KEY>/`: requirements.md, design.md, tasks.md for one Jira story, for example `specs/S1/SCRUM-21/`. `S<n>` is the `[S<n>]` at the start of the story's Jira summary when its requirements.md is first written. The folder stays there if the story moves to a later sprint. If the summary has no `[S<n>]`, ask which sprint before writing the spec.
- `docs/api/openapi.yaml`: the API contract shared by backend and frontend
- `docs/adr/`: Architecture Decision Records
- `backend/app/<feature>/`: courses, search, wishlist, reviews, instructor, auth, sync, admin
- `backend/app/shared/`: config, db, errors, embedding, thai_text, review_guard, scheduler
- `frontend/src/features/<feature>/`: search, course_detail, wishlist, timetable, instructor_studio
- `tests/acceptance/<KEY>/`: acceptance tests owned by the tester
- Nested `AGENTS.md` in `backend/`, `frontend/` and `tests/` add rules for that area

## Architecture (never break)
- Inside a backend feature the flow is `api.py` → `service.py` → `repository.py`. Never skip a layer.
- Business logic lives only in `service.py`. SQL and database access live only in `repository.py`.
- Features import each other only through their `__init__.py` (backend) or `index.ts` (frontend).
- `backend/app/shared/` imports no feature.
- The frontend talks to the backend only through endpoints in `docs/api/openapi.yaml`.
- Endpoints under `/instructor`, `/promo`, `/feedback` and `/admin` check the role before anything else.
- `/feedback/*` returns aggregates or anonymous text only. No response ever contains `student_id`.
- No new abstraction (base class, factory, interface) until there is a second real use.

## Workflow (Spec Driven Development)
1. `spec-requirements <KEY>`: draft `specs/S<n>/<KEY>/requirements.md` in EARS with open questions. Gate 1: Product Owner, developer and tester approve.
2. `spec-design <KEY>`: draft `design.md` and `tasks.md`. Gate 2: backend owner, frontend owner and tester approve the specification pull request.
3. Implement one task from `tasks.md`: propose a plan and wait for approval before editing. Gate 3: the pull request is approved.
- Do not start design while a blocking open question has no answer. Do not start code before Gate 2.
- If behaviour changes during implementation, update the specification in the same pull request.

## Jira
- Site `chanutsunatho.atlassian.net`, project `SCRUM`.
- Read stories with the full description: acceptance criteria sit in the description.
- Never edit a story, its acceptance criteria or its status. Comment only when a person asks, after they approve the text.

## Git and pull requests
- Every change reaches `main` through a pull request, including docs, specs, config and one-line fixes. No exceptions, admins included.
- Work without a Jira task uses `<type>/<short-name>`, for example `docs/pr-rules` or `chore/gitignore`.
- Branch from fresh `main`: `feat/<KEY>/<task>`, for example `feat/SCRUM-21/T3`.
- Commit messages: `type(scope): summary (KEY)`, for example `feat(search): validate query params (SCRUM-21)`.
- One task per pull request. Above about 300 changed lines (excluding tests, lockfiles and generated files), stop and propose a split.
- Open pull requests as drafts and fill every section of `.github/pull_request_template.md`.
- Mark ready only when CI passes. Answer review comments with new commits; never force push after review starts.
- One package manager per side (uv, npm). Always commit `uv.lock` and `package-lock.json`.

## Tests
- Every behaviour change comes with a test that fails without the change.
- Every requirement ID in the specification has at least one test.
- Never delete, skip or loosen a test to make CI pass. Ask instead.

## Skills
- Skills live in two identical copies: `.agents/skills/` and `.claude/skills/`. Change both in the same pull request, using `setup_spec_skills.sh`.

## Ask first
- Adding or upgrading a dependency
- Alembic migrations or any schema change
- Any change to `docs/api/openapi.yaml` outside a contract task
- Anything in `.github/`, `docker-compose.yml` or proxy configuration
- Work outside the current task: open a Jira comment or a new issue instead

## Never
- Edit files in `tests/acceptance/`
- Return or log `student_id` or any student identity
- Commit secrets, `.env` files or real student data
- Push to `main`, merge a pull request or approve one
AGENTS_EOF

write backend/AGENTS.md <<'AGENTS_EOF'
# backend/AGENTS.md

FastAPI, Python, SQLAlchemy, Alembic, PostgreSQL with pgvector and pg_trgm. Package manager: uv only.

## Commands (from backend/)
- Install: `uv sync`
- Tests: `uv run pytest`
- Lint and format: `uv run ruff check .` and `uv run ruff format --check .`
- Migrate local database: `uv run alembic upgrade head`

## Feature layout
`app/<feature>/`: `api.py` (router and input validation), `service.py` (logic), `repository.py` (SQLAlchemy queries), `schemas.py` (Pydantic request and response models), `models.py` (tables)

## Rules
- Add packages with `uv add`, never by editing `pyproject.toml` by hand. Commit `uv.lock`.
- Response schemas never include `student_id` or any student identity. Reviews are anonymous; feedback is aggregate only.
- Role checks for instructor and admin endpoints happen in a FastAPI dependency in `api.py`, before the service is called.
- Schema changes only through a new Alembic migration (Ask first). Never edit a migration that has been merged.
- Keyword search uses pg_trgm with tokens from `shared/thai_text.py` (PyThaiNLP). Semantic search uses pgvector. Both queries live in `search/repository.py`.
- Never compute embeddings inside a request. Leave them to the background job in `shared/scheduler.py`.
- Scheduled jobs must not run twice when the API runs several workers.
- Read settings only from `shared/config.py` (environment variables). No hard coded URLs, keys or passwords.
- Raise the domain errors from `shared/errors.py`. Never return a raw exception message to the client.
AGENTS_EOF

write frontend/AGENTS.md <<'AGENTS_EOF'
# frontend/AGENTS.md

React 19, Vite, TypeScript, TanStack Router and TanStack Query. Static build, no server side rendering. Package manager: npm only.

## Commands (from frontend/)
- Install: `npm ci`
- Dev server: `npm run dev`
- Checks: `npm run lint`, `npm run typecheck`, `npm run test`
- Build: `npm run build`

## Layout
- `src/features/<feature>/`: search, course_detail, wishlist, timetable, instructor_studio. Each has its components, hooks, `api.ts` and an `index.ts`.
- `src/shared/`: the API client, shared UI components and utilities
- `src/routes/`: TanStack Router routes

## Rules
- Add packages with `npm install`. Commit `package-lock.json`. Never use yarn or pnpm.
- Call the backend only through the client in `src/shared/api/`. Request and response types follow `docs/api/openapi.yaml`.
- Server data only through TanStack Query hooks. No `fetch` inside components.
- Features import each other only through their `index.ts`.
- TypeScript strict mode. No `any` without a comment explaining why.
- Every loading, empty and error state named in a requirement has a component test.
- Import only packages listed in `package.json`.
AGENTS_EOF

write tests/AGENTS.md <<'AGENTS_EOF'
# tests/AGENTS.md

This folder belongs to the tester.

- Agents must not create, edit or delete anything under `tests/acceptance/`. Read the tests to understand expected behaviour. If a test looks wrong, say so in the pull request instead of changing it.
- Acceptance tests live in `tests/acceptance/<KEY>/`, at least one per requirement ID, named after it, for example `test_R1_keyword_matches_code_and_name`.
- Tests call the API over HTTP as a real client would. They never import application code.
- Run from `backend/`: `uv run pytest ../tests/acceptance`
AGENTS_EOF

[ -s CLAUDE.md ] || { echo "@AGENTS.md" > CLAUDE.md; echo "written  CLAUDE.md"; }

echo
echo "Done. Next:"
echo "  cd backend"
echo "  uv init --bare"
echo "  uv add fastapi uvicorn sqlalchemy alembic"
echo "  uv add --dev pytest ruff"
echo "  uv run alembic init migrations"
