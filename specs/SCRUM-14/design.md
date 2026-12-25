# Design: SCRUM-14 Foundation (ERD, API contract, scaffold, CI)

Inputs: `requirements.md` (answers of 2026-12-22), `docs/architecture.md`, the requirements of SCRUM-16, SCRUM-19, SCRUM-21, SCRUM-25 and SCRUM-30.

## 1. Approach

SCRUM-14 builds the base the other Sprint 1 stories stand on. It contains no feature logic. The contract comes first: `docs/api/openapi.yaml` fully describes every Sprint 1 endpoint before any backend code exists. Frontend and tester can then work against it with Mock Service Worker while backend catches up, and a contract test keeps the FastAPI routes and the file in step. One ERD draws every table, but each table's migration ships with the story that owns it. SCRUM-14 ships only the migration tooling and a baseline migration that enables the database extensions. The whole stack (proxy, api, db) starts locally with `docker compose up -d`. The same images run on staging (Render), and CI must pass before a deploy can start.

## 2. Changes by layer

### Docs
| File | Change | Task |
|---|---|---|
| `docs/api/openapi.yaml` | OpenAPI 3.1: shared components, `/health`, `/auth/*`, `/instructor/ping` | T1 |
| `docs/api/openapi.yaml` | `/courses/search`, `/courses/departments`, `/courses/{course_id}` | T2 |
| `docs/erd.md` | Mermaid ERD plus one column table per entity, with the owning story of each table | T3 |
| `docs/adr/0001-application-stack.md` | FastAPI + SQLAlchemy 2 (sync) + Alembic, React 19 + Vite + TanStack, PostgreSQL 17 + pgvector + pg_trgm, uv, npm, Node 24 LTS, Python 3.12, GitHub Actions | T4 |
| `docs/adr/0002-error-format.md` | RFC 9457 problem documents with `code` and `invalid_params` | T1 |
| `docs/adr/0003-reverse-proxy-caddy.md` | Caddy as the edge proxy | T11 |
| `docs/adr/0004-staging-on-render.md` | Staging on Render free web services, database host, deploy hook | T12 |
| `docs/architecture.md` | §3.4 add `validation.py`, `request_log.py`. §3.5 embeddings in their own table. §3.7 staging. §7 mark answered decisions with their ADR. Each change lands in the task that causes it | T3, T4, T11, T12 |
| `README.md` | "Run locally" (T11) and "Staging" (T12) sections replace the bootstrap notes | T11, T12 |

### Backend (`backend/`)
| File | Change | Task |
|---|---|---|
| `pyproject.toml`, `uv.lock`, `.python-version` | Project and dependencies (list in §9) | T4 |
| `app/main.py` | `create_app()`: mounts routers under `/api`, installs error handlers and the request log middleware | T4, T6, T7 |
| `app/shared/config.py` | `Settings` from environment: `DATABASE_URL`, `APP_ENV`, `APP_VERSION`, `LOG_LEVEL` | T4 |
| `app/shared/db.py` | SQLAlchemy engine (psycopg 3), session factory, `get_session` dependency | T4 |
| `app/health/` (`__init__`, `api`, `service`, `repository`) | `GET /health`: repository runs `SELECT 1`, service builds the status | T4 |
| `alembic.ini`, `migrations/env.py`, `migrations/versions/0001_enable_extensions.py` | Alembic reads `DATABASE_URL` from `Settings`. Baseline: `CREATE EXTENSION vector`, `pg_trgm` | T5 |
| `app/migrate.py` | `uv run python -m app.migrate`: upgrades to head, prints `Applied N migration(s), now at <rev>` | T5 |
| `app/shared/errors.py` | `DomainError(code, status, detail)` and subclasses (not found, not authenticated, forbidden, not implemented, service unavailable). Handlers turn domain errors, request validation errors, Starlette HTTP errors and unhandled exceptions into problem documents. T4 starts it with `DomainError`, `ServiceUnavailableError` and their handler, which `/health` needs for its 503. T6 adds the rest. T7: the 500 handler runs outside every user middleware, so it reads the request id from the request state, adds `X-Request-ID` to the 500 response and puts `request_id=<id>` (or `-`) in its "unhandled exception" log message | T4, T6, T7 |
| `app/shared/validation.py` | Shared parameter types (`DayOfWeek`, `ClockTime`, `TimeWindow`, `Limit`, `Offset`, `SearchText`), the `NoNul` check that any free-text field reuses to reject the NUL character, and the conversion from validation errors to `invalid_params`. A field that is not allowed is named by the object that holds it, never by the key the user sent. Handlers take a Pydantic parameter model (`Annotated[Model, Query()]`), so invalid input never reaches a service | T6 |
| `app/shared/request_log.py` | Pure ASGI middleware with a stdlib JSON formatter: one line per request, at INFO on stdout, at the level `LOG_LEVEL` sets (any case; an unknown value stops the app at startup). The server makes a new request id for every request, ignores a client's `X-Request-ID`, sets it as the `X-Request-ID` response header and keeps it in `scope["state"]`. `route` is `scope["route"].path`, the path template without `/api` as in the contract, or null when no route matches. A filter silences uvicorn's access log, which prints query strings. The middleware is added last in `create_app()`, so it is the outermost one | T7 |
| `Dockerfile` | python 3.12 slim + uv. Entry point runs `app.migrate`, then uvicorn on port 8000 | T11 |
| `tests/` | `contract/`, `health/`, `shared/`, `repo/`, `test_migrate.py` (see §7) | each task |

### Frontend (`frontend/`)
| File | Change | Task |
|---|---|---|
| `package.json`, `package-lock.json`, `.nvmrc`, `vite.config.ts`, `tsconfig*.json`, `eslint.config.js`, `index.html` | Vite + React 19 + TypeScript, Vitest (jsdom). Scripts: `dev`, `dev:mock`, `lint`, `typecheck`, `test`, `build`, `gen:api`. The dev server proxies `/api` to `localhost:8000` | T8 |
| `src/shared/api/schema.d.ts` | Generated from `docs/api/openapi.yaml` by `openapi-typescript` (committed, generated) | T8 |
| `src/shared/api/client.ts`, `problem.ts` | The one API client (`openapi-fetch`, base URL `/api`). A non-2xx response throws `ApiError` that carries the `Problem` | T8 |
| `src/mocks/` | MSW setup for the browser (`npm run dev:mock`) and for Vitest. Each feature adds its handlers here | T8 |
| `src/main.tsx`, `src/app/router.tsx` | QueryClient and code-based TanStack Router. Routes: `/` → `/search`, `/search`, `/courses/$courseId`, `/wishlist`, `/timetable`, `/reviews`, `/instructor/courses`, `/instructor/courses/new`, `/instructor/stats`, `/instructor/feedback`. Each feature story later replaces its placeholder page | T8, T9 |
| `src/app/AppShell.tsx`, `src/app/menu.ts` | Layout, header, role menu. `menu.ts` holds one list of links for each kind of user | T9 |
| `src/features/auth/` (`index.ts`, `useCurrentUser.ts`, mock handler) | `useCurrentUser()`: TanStack Query on `GET /auth/me`; a 401 means anonymous. SCRUM-16 builds login and logout on top of it | T9 |

Menu (R6–R8, R15), as in Figma ([student](https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-2132), [instructor](https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-5261)):

| Who | Links |
|---|---|
| Student | หน้าหลัก `/search`, ตาราง `/timetable`, รีวิว `/reviews`, Wishlist `/wishlist` |
| Instructor | หน้าหลัก `/instructor/courses`, สถิติ `/instructor/stats`, เพิ่มรายวิชา `/instructor/courses/new`, การตอบกลับ `/instructor/feedback` |
| Anonymous, admin | ค้นหาวิชา `/search`, ตาราง `/timetable` |

An instructor has no link to course search, but `/search` still opens for everyone, because the endpoint is public. A page that no story has built yet says "ยังไม่เปิดให้ใช้".

Top bar (R16, R17): a visitor sees the ModHub logo and a "เข้าสู่ระบบ" link to `/api/auth/login`. A signed-in user sees their name and no logo, as in Figma. While `GET /auth/me` is loading, the bar keeps its height and shows neither, so it does not flicker. SCRUM-16 adds the logout button next to the name.

Without login a visitor can use search, course details and, from SCRUM-27, the timetable planner. The planner then cannot tell whether a course clashes with the visitor's real courses. The full list of what needs login is in GitHub issue #29; each later story puts its own part in its specification.

### Infrastructure
| File | Change | Task |
|---|---|---|
| `.github/workflows/ci.yml` | Jobs `backend-lint`, `backend-test`, `frontend-lint`, `frontend-test`, `contract`, `acceptance` on pull requests and on pushes to `main` | T10 |
| `.github/workflows/ci.yml` | Job `stack-smoke`: builds the images, runs `docker compose up -d`, requires `/api/health` = 200 within 10 s of the database being healthy | T11 |
| `.github/workflows/ci.yml` | Job `deploy-staging`: needs every other job, runs only on push to `main` | T12 |
| `docker-compose.yml` | `db` (pgvector/pgvector:pg17, volume, health check every 1 s), `api` (waits for a healthy `db`), `proxy` (port 8080). Defaults are built in, so a clean clone needs no `.env` | T11 |
| `proxy/Dockerfile`, `proxy/Caddyfile`, `.dockerignore` | Multi-stage: Node builds the React app, Caddy serves it. `/api/*` goes to `{$API_UPSTREAM}` (default `api:8000`), every other path falls back to `index.html` | T11 |
| `.env.example` | Documents the overridable variables, dev values only | T11 |

The `scheduler` container (ADR from 2026-12-20) is not part of SCRUM-14: there is no job yet. It arrives with the first job (registrar sync or SCRUM-22), together with its ADR.

## 3. Contract

Conventions:
- OpenAPI 3.1, `servers: [{url: /api}]`. The paths below are relative to `/api`.
- Each operation states `x-roles` (who may call it). SCRUM-16 enforces roles with its guard. In the contract, every role-limited operation lists 401 and 403.
- Each operation lists its success response and every error response. All errors use `application/problem+json` and the `Problem` schema.
- Field names are snake_case. `day_of_week` is ISO 1 (Monday) to 7 (Sunday). Times are `HH:MM`, 24-hour, Asia/Bangkok. Course and section ids are integers. A user id is an opaque string.
- Whoever changes `openapi.yaml` runs `npm run gen:api` in the same pull request. Otherwise the `contract` job fails.

| Method and path | Roles | Story | Input | Success | Errors |
|---|---|---|---|---|---|
| `GET /health` | public | 14 | none | 200 `Health` | 503 `service_unavailable` |
| `GET /auth/login` | public | 16 | query `redirect_to` (relative path, default `/`) | 302 to the provider's login page (mock: `/login/mock`) | 400 `validation_error` (absolute URL, open redirect) |
| `GET /auth/mock/accounts` | public, mock provider only | 16 | none | 200 `{items: [{account_id, name, role}]}` | 404 `not_found` when the provider is not mock |
| `POST /auth/mock/login` | public, mock provider only | 16 | body `{account_id}` (1–64 chars) | 200 `CurrentUser` + `Set-Cookie` session | 400 `validation_error`, 401 `unknown_account`, 404 `not_found` |
| `POST /auth/logout` | any | 16 | session cookie | 204, cookie cleared (repeat calls also get 204) | none |
| `GET /auth/me` | signed in | 16 | session cookie | 200 `CurrentUser` | 401 `not_authenticated` |
| `GET /instructor/ping` | instructor | 16 | session cookie | 200 `{status: "ok"}` | 401 `not_authenticated`, 403 `forbidden` |
| `GET /courses/search` | public | 19, 21 | query `q` (≤ 300 chars, no NUL character, optional), `dept`, `day` (1–7), `time` (`HH:MM-HH:MM`), `mode` (`keyword` default, or `semantic`), `limit` (1–50, default 20), `offset` (0 to 2^63 − 1, default 0) | 200 `SearchResponse` | 400 `validation_error` naming the parameter, 501 `not_implemented` for `mode=semantic` in S1 |
| `GET /courses/departments` | public | 21 | none | 200 `{items: [string]}` | none |
| `GET /courses/{course_id}` | public | 19 | path `course_id` (integer) | 200 `CourseDetail` | 400 `validation_error`, 404 `course_not_found` |

With no `q` and no filter, `/courses/search` is the course list of SCRUM-19 R3, so no separate list endpoint is needed. Filters (added in T2): `q` and `dept` apply to the course; `day` and `time` must hold for one section together, and a section matches `time` when it lies inside the range (starts at or after the first time, ends at or before the second). An unknown `dept` gives an empty result, not an error. The mock endpoints sit behind `/auth/login`. When SSO arrives (SCRUM-18), `/auth/login` redirects to the identity provider, a callback endpoint is added, and the mock endpoints answer 404. The UI keeps linking to `/auth/login` and reading `/auth/me`, so it does not change (SCRUM-16 R9, R13). Session cookie: `modhub_session`, `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`. Its lifetime belongs to SCRUM-16 Q2.

Schemas:
- `Problem`: `type` (`about:blank`), `title`, `status`, `detail`, `instance` (request path), `code`, optional `invalid_params: [{name, in: query|path|body, reason}]`.
- `Health`: `status` (`ok`), `db` (`ok`), `version` (git commit of the image).
- `CurrentUser`: `id`, `name`, `role` (`student` | `instructor` | `admin`).
- `Section`: `section_id`, `section_no`, `instructor_name` (nullable), `day_of_week`, `start_time`, `end_time`.
- `CourseCard`: `course_id`, `code`, `name_th`, `name_en` (nullable), `department`, `credits`, `average_rating` (number 1.0–5.0 or `null` when there are no reviews), `review_count`, `sections` (the sections that match the filters; all sections when no filter is set).
- `CourseDetail`: `CourseCard` fields + `detail` (nullable). `sections` always lists every section.
- `SearchResponse`: `items: [CourseCard]`, `total`, `limit`, `offset`.

Answers to other stories' open questions that this contract uses (agreed 2026-12-22, default unless noted). Owners copy them into their stories' requirements:

| Story question | Answer |
|---|---|
| SCRUM-16 Q1 session | HttpOnly cookie |
| SCRUM-16 Q4 test-account login | identifier only, picked from a list |
| SCRUM-16 Q5 user id | opaque string |
| SCRUM-16 Q6 instructor-only probe | dedicated probe, placed at `GET /instructor/ping` so it sits under the role-checked prefix |
| SCRUM-19 Q3 day and time | ISO day 1–7 + `HH:MM` 24-hour |
| SCRUM-19 Q4 course names | `name_th` + `name_en` |
| SCRUM-19 Q6 rating without reviews | changed: `average_rating: null` + `review_count: 0`; the UI shows "ยังไม่มีรีวิว", never 0 |
| SCRUM-19 Q8 import | CLI only, no HTTP endpoint in S1 |
| SCRUM-21 Q1 parameters | `dept` = department code, `day` = 1–7, `time` = `HH:MM-HH:MM` |
| SCRUM-21 Q3 `q` length | changed: 300 characters (Unicode code points), the same for `keyword` and `semantic`, so natural-language queries fit |
| SCRUM-21 Q4 pagination | offset + limit, default 20 |
| SCRUM-21 Q5 multi-select | single value per filter; changed 2026-12-24: several values, OR within a filter, AND across filters (SCRUM-21 requirements Q5) |

## 4. Data

SCRUM-14 creates no table. `docs/erd.md` (T3) draws all of them. Each owning story's migration pull request writes the final columns and updates the ERD in the same pull request. Columns that depend on an open question of the owning story are marked "proposed" in the ERD.

Naming: plural table names (`user` is a reserved word in PostgreSQL). Primary keys are `<entity>_id`, and foreign keys reuse that name.

| Table | Columns | Keys and foreign keys (on delete) | Owner |
|---|---|---|---|
| `users` | `user_id` uuid, `external_id` text unique (provider subject), `name`, `role` check in (student, instructor, admin), `created_at` timestamptz | PK `user_id` | SCRUM-16 |
| `courses` | `course_id` bigint identity, `code` unique, `name_th`, `name_en` null, `detail` null, `department`, `credits` smallint, `created_at`, `updated_at` | PK `course_id` | SCRUM-19 |
| `sections` | `section_id` bigint identity, `course_id`, `section_no`, `instructor_id` null, `day_of_week` smallint 1–7, `start_time` time, `end_time` time > `start_time` | FK courses (cascade), FK users (set null), unique (`course_id`, `section_no`) | SCRUM-19 |
| `wishlists` | `student_id`, `course_id`, `created_at` timestamptz | PK (`student_id`, `course_id`), FK users (cascade), FK courses (restrict), index `course_id` | SCRUM-25 |
| `reviews` | `review_id` bigint identity, `course_id`, `student_id` null (server-internal), `rating` smallint 1–5, `review_text` varchar(2000), `created_at`, `updated_at` | FK courses (restrict), FK users (set null), unique (`student_id`, `course_id`) | SCRUM-30 |
| `promos` | `promo_id` bigint identity, `course_id`, `author_id` null, `title`, `body`, `image_path` null, `created_at`, `updated_at` | FK courses (cascade), FK users (set null) | SCRUM-34 (S4) |
| `course_embeddings` | `course_id`, `model`, `source_hash`, `embedding` vector(N, from SCRUM-74), `updated_at` | PK and FK courses (cascade), HNSW index (cosine) | SCRUM-22 (S2) |

No table stores timetable plans: the PO decided on 2026-12-22 that the timetable simulator (SCRUM-27) only draws plans in the browser and saves nothing.

Search indexes (SCRUM-21 SRCH-11): btree `courses.department`, `sections (day_of_week, start_time)`, `sections.instructor_id`; GIN trigram on `courses.code`, `name_th`, `name_en` and `users.name`.

Embeddings go in their own table, not in a `courses.text_embedding` column as `docs/architecture.md` §3.5 says: the daily sync upserts course rows while the embedding job writes separately, `source_hash` tells which courses changed, and a model change does not touch `courses`. T3 updates §3.5.

The only SCRUM-14 migration is `0001_enable_extensions` (`vector`, `pg_trgm`). **Ask first: schema change.** Stories in the sprint add migrations in parallel, so a test requires exactly one Alembic head. A pull request that creates a second head must rebase onto the current head.

## 5. Errors

| Requirement | Condition | Response |
|---|---|---|
| R9 | `DomainError` raised in a service | its `status`, problem document with its `code` and `detail` |
| R9, R10 | invalid query, path or body value | 400 `validation_error`, one `invalid_params` entry per bad field. The rejected value is never echoed |
| R9 | route does not exist, or wrong method | 404 `not_found`, 405 `method_not_allowed` |
| R9 | unhandled exception | 500 `internal_error`, generic `detail`. The stack trace goes to the log only |
| R4 | database unreachable during `/health` | 503 `service_unavailable` |
| R14 | any CI job fails | `deploy-staging` is skipped. The run page names the failed job |

Codes reserved in the contract for Sprint 1 stories: `not_authenticated` 401, `unknown_account` 401, `forbidden` 403, `course_not_found` 404, `not_implemented` 501. Codes never change once published. New codes are added in contract tasks.

## 6. Security and privacy

- Roles: SCRUM-14 adds no role-limited endpoint. The contract states `x-roles` for each operation. `/instructor/ping` is instructor-only, and SCRUM-16's guard runs before anything else (architecture rule).
- `/auth/me` returns only the caller's own `id` (an opaque UUID, not the KMUTT student number), `name` and `role`.
- `users.external_id` (the mock account now, the SSO subject later, possibly a student number) never appears in a response or a log. `reviews.student_id` is server-internal (SCRUM-30).
- Request log fields: `time`, `level`, method, path without query string, route template, status, `duration_ms`, `request_id`. Never logged: query strings (`q` may contain a person's name), headers, cookies, bodies, user ids.
- Caddy writes no access log; the API writes the request log. Caddy's own log lines, such as an error when the API is down, drop the query string and the request headers (`proxy/Caddyfile`).
- The request id is made by the server; a client's `X-Request-ID` is ignored. The "unhandled exception" log message carries the same id, so a stack trace can be matched to its request line.
- A log line is ASCII only (JSON escapes Thai as `\uXXXX`), so no line is lost on a non-UTF-8 stdout. An unhandled exception is logged as status 500 and raised again. A request cancelled before a response started is logged with `status: null`.
- Problem documents never echo input values or stack traces.
- Staging is public and uses mock login. It holds seed data only, never real student data.
- Secrets live in the GitHub `staging` environment and in Render. `.env` is git-ignored. `.env.example` and the compose defaults hold dev-only values.

## 7. Tests by requirement

| Req | Test | Level | Task |
|---|---|---|---|
| R1 | `backend/tests/contract/test_erd.py::test_erd_lists_every_core_entity_with_primary_key` | unit | T4 |
| R2 | `backend/tests/contract/test_openapi.py::test_spec_is_valid_openapi_3_1`, `::test_every_operation_has_success_and_problem_errors`, `::test_every_sprint1_operation_is_specified` | unit | T4 |
| R2 | `::test_every_app_route_is_in_contract` | integration | T4 |
| R2 | CI `contract` job: `npm run gen:api` leaves `schema.d.ts` unchanged | CI | T10 |
| R3 | CI `stack-smoke` follows the README Docker path from a clean checkout. The reviewer runs the hot-reload path by hand | CI, manual | T11 |
| R4 | `backend/tests/health/test_health.py` (200 with `db: ok`; 503 problem when the database is down) | integration | T4 |
| R4 | CI `stack-smoke`: `/api/health` through Caddy = 200 within 10 s of the database being healthy: `docker compose up -d --wait db`, then the clock starts and `docker compose up -d` runs | CI | T11 |
| R5 | `backend/tests/test_migrate.py::test_reports_applied_count` (empty database → 1, rerun → 0), `::test_single_head` | integration | T5 |
| R6 | `frontend/src/app/AppShell.test.tsx` "student sees student links and no instructor link" | component | T9 |
| R7 | same file, "instructor sees instructor links, no student link and no course search" | component | T9 |
| R8 | same file, "anonymous sees the login link and public links only" | component | T9 |
| R15 | same file, "admin sees public links only" | component | T9 |
| R8, R15 | same file, the public links are ค้นหาวิชา and ตาราง | component | T13 |
| R16 | same file, "a visitor sees the logo and the login link" | component | T13 |
| R17 | same file, "a signed-in user sees their name and no logo" | component | T13 |
| R9 | `backend/tests/shared/test_errors.py` (domain error, 404, 405, 500; `application/problem+json`; body validates against the contract `Problem` schema) | integration | T6 |
| R10 | `backend/tests/shared/test_validation.py` (bad parameter → 400 naming it, value not echoed, handler body not run) | integration | T6 |
| R11 | `backend/tests/shared/test_request_log.py` (one JSON line with exactly the allowed fields for 200, 400, 404, 405 and 500; route template or null; no query string, header, cookie or body; a raised exception is logged as 500, raised again, and its 500 response and stack trace carry the logged request id; a cancelled request has `status: null`; server-made request id; ASCII line for a Thai path; `LOG_LEVEL` in any case, unknown value fails; no duplicate lines when the app is built twice; uvicorn's access log stays off) | integration | T7 |
| R12 | `backend/tests/repo/test_ci_workflow.py::test_runs_on_push_to_main_and_pull_requests`, `::test_has_lint_unit_and_contract_jobs`; the CI run on the T10 pull request | unit, CI | T10 |
| R13 | First run of `deploy-staging` on `main`: job summary shows the URL, and the smoke step sees `version` = commit SHA. Recorded in the T12 pull request | manual | T12 |
| R14 | `test_ci_workflow.py::test_deploy_needs_every_other_job`, `::test_deploy_only_on_push_to_main` | unit | T12 |

Acceptance tests for R1–R17 belong to the tester, in `tests/acceptance/SCRUM-14/`. The CI `acceptance` job runs them and treats "no tests collected" as a pass.

## 8. Alternatives considered

1. **Skeleton contract, each story writes its own endpoints.** Rejected (Q7): the frontend of each story would wait for that story's Gate 2.
2. **Code-first contract (FastAPI generates OpenAPI).** Rejected: the frontend would wait for backend code. The route test gives the same alignment with a design-first file.
3. **Custom error envelope `{code, message}`.** Rejected (Q5): RFC 9457 is a standard that clients and tools already know.
4. **Embedding as a column on `courses`** (architecture §3.5). Rejected for the reasons in §4. FND-01 also lists embedding as an entity of its own.
5. **Async SQLAlchemy.** Rejected for now: sync code is simpler, and heavy CPU work runs in the scheduler container, not in requests.
6. **Render static site with a rewrite to the api, instead of the Caddy image on staging.** Rejected for now: it would not test the Caddy config that production uses. It stays the fallback if two sleeping services start too slowly (T12).

## 9. Risks and open items

Needs approval (Ask first):
- New dependencies. Backend: `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `psycopg[binary]`, `alembic`, `pydantic-settings`; dev: `pytest`, `httpx`, `ruff`, `openapi-spec-validator`, `pyyaml`. Frontend: `react`, `react-dom`, `@tanstack/react-router`, `@tanstack/react-query`, `openapi-fetch`; dev: `vite`, `@vitejs/plugin-react`, `typescript`, `eslint`, `typescript-eslint`, `eslint-plugin-react-hooks`, `vitest`, `jsdom`, `@testing-library/react`, `@testing-library/jest-dom`, `openapi-typescript`, `msw`.
- Migration `0001_enable_extensions` (T5).
- `.github/workflows/ci.yml` (T10, T11, T12), `docker-compose.yml` and `proxy/` (T11).
- `docs/api/openapi.yaml` is changed here only by the contract tasks T1 and T2.

Open items:
- **Other stories' answers:** the 12 answers in §3 must be copied into the requirements of SCRUM-16, 19 and 21 by their owners (not in this pull request). The ERD columns of SCRUM-25 and SCRUM-30 use their suggested defaults, marked "proposed".
- **Public pages:** search and course detail are public (R8). Confirmed in the team meeting of 2026-12-24 (GitHub issue #29).
- **`/courses/departments`** is added so the SCRUM-21 department dropdown has data. It is not one of SCRUM-21's subtasks. Confirm with the SCRUM-21 owner.
- **One meeting per section:** a section has one day and time. If registrar data has sections that meet twice a week, `sections` needs a child table. Check with the first CSV.
- **No term column:** course `code` is unique. Several terms would need a term key.
- **10-second health bound:** measured in T11 from `docker compose up -d`, it took 7 to 10.4 s on cold CI runners, about 4 s of it the first start of PostgreSQL, and failed at random. The Product Owner decided on 2026-12-25 to keep 10 s but start the clock once the database is healthy (R4, Q6).
- **Render free tier** (sleep after idle, free Postgres expiry, private network on the free plan) is not verified for December 2026. T12 checks it, picks the database host (Render Postgres or Neon) and records both in ADR 0004. `API_UPSTREAM` may need the api's public URL.
- A person must create the Render services, the database and the GitHub `staging` environment secrets before T12 can merge. Branch protection on `main` that requires the CI checks is a repository setting for an admin.
