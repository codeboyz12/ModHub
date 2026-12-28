# AGENTS.md

Rules for every coding agent in this repository (Claude Code, Codex, Antigravity and others).
The agent drafts. A person owns every change: if the author cannot explain a line, it does not merge.

Project: course search for the elective courses of each department, opened by its own instructors. The pilot is the Mathematics department. General Education (GenEd) and Language (LNG) courses are out of scope. Jira project `SCRUM`.

## Commands
- Backend, from `backend/`, uv only: `uv sync`, `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
- Frontend, from `frontend/`, npm only: `npm ci`, `npm run lint`, `npm run typecheck`, `npm run test`, `npm run build`
- Acceptance tests, from `backend/`: `PYTHONPATH=. uv run pytest ../tests/acceptance`. They live outside `backend/`, so `PYTHONPATH` lets them `import app`, as in CI. Exit code 5 means there are no tests yet.
- Local stack: `docker compose up -d`
- Run every check for the area you changed before saying a task is done.

## System
React frontend and FastAPI backend behind one proxy, PostgreSQL with pgvector, deployed with Docker Compose on one VM. Full description and open decisions: `docs/architecture.md`.

## Repository map
- `specs/S<n>/<KEY>/`: requirements.md, design.md, tasks.md for one Jira story, for example `specs/S1/SCRUM-21/`. `S<n>` is the `[S<n>]` at the start of the story's Jira summary when its requirements.md is first written. The folder stays there if the story moves to a later sprint. If the summary has no `[S<n>]`, ask which sprint before writing the spec.
- `docs/api/openapi.yaml`: the API contract shared by backend and frontend
- `docs/adr/`: Architecture Decision Records
- `backend/app/<feature>/`: courses, search, wishlist, reviews, instructor, auth, sync, admin
- `backend/app/shared/`: config, db, errors, embedding, thai_text, review_guard, scheduler
- `frontend/src/features/<feature>/`: search, course_detail, wishlist, timetable, instructor_studio
- `tests/acceptance/<KEY>/`: acceptance tests owned by the tester
- Nested `AGENTS.md` in `backend/`, `frontend/` and `tests/` add rules for that area
- `docs/architecture.md`: full system description. Read it before any design work.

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
- Start a task only when every task in its `Needs` is merged, in this story (`T2`) or another (`SCRUM-14/T5`). A `<KEY>/?` entry means the dependency is not known yet: ask before starting.
- Do not start design while a blocking open question has no answer. Do not start code before Gate 2.
- If behaviour changes during implementation, update the specification in the same pull request.

## Jira
- Site `chanutsunatho.atlassian.net`, project `SCRUM`.
- Read stories with the full description: acceptance criteria sit in the description.
- Never edit the summary, description or acceptance criteria of an issue. Comment only when a person asks, after they approve the text.
- Keep Jira status in step with the work, and report every move in your reply. Each task in `tasks.md` names its Jira subtask; several tasks may share one. Move the subtask:
  - to In Progress when work on any of its tasks starts;
  - to In Review when every one of its tasks is merged or in an open pull request that has reviewers requested or is marked ready;
  - to Done when every one of its tasks is merged.
- Move the story to In Progress when its first task starts. Only a person moves a story to Done, after its acceptance tests pass.
- Move only issues of the story you are working on. Ask before moving an issue back to an earlier status.
- Each time work starts or a pull request is merged, update Jira as above, then regenerate the sprint status page (https://codeboyz12.github.io/ModHub/) so it shows the same statuses:
  1. Read the sprint's stories (JQL `sprint = <id>`) and their subtasks (`parent in (<story keys>)`) through the Atlassian MCP.
  2. Write them to a JSON file outside the repository, in the format given in `scripts/gen_sprint_status.py`.
  3. Run `python3 scripts/gen_sprint_status.py <N> --from-json <file> --out <dir>`, where `<dir>` is a worktree of the `sprint-status` branch, then commit and push that branch.
  Never edit the generated pages by hand.

## Git and pull requests
- Every change reaches `main` through a pull request, including docs, specs, config and one-line fixes. No exceptions, admins included.
- The `sprint-status` branch holds only the generated sprint pages that GitHub Pages serves. It is the one branch you push to without a pull request, and it never merges into `main`.
- Work without a Jira task uses `<type>/<short-name>`, for example `docs/pr-rules` or `chore/gitignore`.
- Branch from fresh `main`: `feat/<KEY>/<task>`, for example `feat/SCRUM-21/T3`.
- Commit messages: `type(scope): summary (KEY)`, for example `feat(search): validate query params (SCRUM-21)`.
- One task per pull request. Above about 300 changed lines (excluding tests, lockfiles and generated files), stop and propose a split.
- Open pull requests as drafts and fill every section of `.github/pull_request_template.md`.
- Request reviewers by these rules. GitHub never lets the author review or approve their own pull request.
  - Backend work (a task with `Role backend`, or changes under `backend/`): `codeboyz12`. When `codeboyz12` is the author, `MuhiMuhi404` (ซี) reviews instead.
  - Frontend work (a task with `Role frontend`, or changes under `frontend/`): `Chanatip01` (ปีใหม่). When `Chanatip01` is the author, the Product Owner's review is enough. A backup frontend reviewer, for when `Chanatip01` is away, will be named here.
  - A pull request that changes only docs, specs or `.github/`, with `codeboyz12` as the author: `Chanatip01` approves.
  - A pull request with both backend and frontend changes gets both reviewers.
  - The Product Owner, `codeboyz12`, also reviews every pull request.
  - An agent opens pull requests under the GitHub account of the `gh` token it uses, usually `codeboyz12`. So a backend pull request from an agent goes to `MuhiMuhi404`.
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
