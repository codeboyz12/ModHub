# SCRUM-14 [S1] โครงสร้างระบบที่พร้อมใช้ (ERD, API contract, scaffold, CI)
Source: Jira SCRUM-14, read 2026-12-20, sprint S1 — วางฐาน + ค้นหาวิชาได้ (2026-12-21 → 2027-01-17)
Parent epic: SCRUM-4 Foundation & QA

## Acceptance criteria (as written)
- AC1: ERD และ OpenAPI contract ครอบคลุมทุก endpoint
- AC2: รัน app shell ได้ มี role-based menu
- AC3: CI รัน test และ deploy ขึ้น staging ได้

## Subtasks (as written)
- FND-01 (SCRUM-37) · Design ERD / schema for all core tables (user, course, section, wishlist, plan, review, promo, embedding) — Database
- FND-02 (SCRUM-38) · Write API contract (OpenAPI) for every endpoint in this table — API; depends on FND-01
- FND-03 (SCRUM-39) · Project scaffold, env config, DB migrations — Backend; depends on FND-01
- FND-04 (SCRUM-40) · App shell: layout, routing, role-based menu (student / instructor) — UI; depends on FND-02
- FND-05 (SCRUM-41) · Shared error format, input-validation helper, logging — Backend; depends on FND-03
- FND-06 (SCRUM-42) · CI pipeline, test setup, staging deploy — Cross-cutting; depends on FND-03

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | THE SYSTEM SHALL publish an ERD at a committed path covering entities user, course, section, wishlist, plan, review, promo, and embedding, each with primary key, foreign keys, and column list. | AC1, FND-01 |
| R2 | THE SYSTEM SHALL publish an OpenAPI 3.x document at `docs/api/openapi.yaml` describing every planned endpoint with request body, success response, and error response for each. | AC1, FND-02 |
| R3 | THE SYSTEM SHALL provide a documented bootstrap sequence (install dependencies, apply migrations, start the app) that a developer can run from a clean clone. | FND-03 |
| R4 | WHEN a developer runs the documented start command on a clean clone, THE SYSTEM SHALL respond to a health-check endpoint on the configured port within [pending Q6] seconds. | AC2, FND-03 |
| R5 | THE SYSTEM SHALL apply all declared migrations when the documented migrate command is run, and report the number of migrations applied. | FND-03 |
| R6 | WHILE a user is signed in with role `student`, THE SYSTEM SHALL render the student navigation menu and hide every link marked instructor-only. | AC2, FND-04 |
| R7 | WHILE a user is signed in with role `instructor`, THE SYSTEM SHALL render the instructor navigation menu and hide every link marked student-only. | AC2, FND-04 |
| R8 | WHILE no user is signed in, THE SYSTEM SHALL render only the login entry point and the public links. | AC2, FND-04 |
| R9 | IF an API handler raises a validation or domain error, THEN THE SYSTEM SHALL respond with the shared error payload containing a stable error code, a human-readable message, and the HTTP status. | FND-05 |
| R10 | THE SYSTEM SHALL provide a shared input-validation helper that every API handler uses to validate request params before running business logic. | FND-05 |
| R11 | WHEN any API request is handled, THE SYSTEM SHALL emit one structured log line containing request method, path, status, and duration. | FND-05 |
| R12 | WHEN a commit is pushed to the default branch, THE SYSTEM SHALL run the CI pipeline that executes lint, unit tests, and contract tests, and report pass or fail per job. | AC3, FND-06 |
| R13 | WHEN CI passes on the default branch, THE SYSTEM SHALL deploy the built artefacts to the staging environment and expose a reachable URL. | AC3, FND-06 |
| R14 | IF any CI job fails, THEN THE SYSTEM SHALL block the deploy step and surface the failing job name in the pipeline report. | AC3, FND-06 |

## Open questions
### Q1 Backend and frontend stack
Gap: AC1 names ERD + OpenAPI but no language, framework, or DB engine is fixed.
Options: (a) FastAPI (Python) + React (Next.js) + Postgres; (b) NestJS (Node) + Next.js + Postgres; (c) Spring Boot + React + Postgres.
Suggested default: (a), because the embedding spike (SCRUM-74) is easiest in Python and the team is reportedly stronger there.
Blocks: R3, R4, R5, R12. The choice must be recorded as an ADR in `docs/adr/`.

### Q2 CI host
Gap: CI pipeline is required but the host is not named.
Options: (a) GitHub Actions; (b) GitLab CI; (c) CircleCI.
Suggested default: (a), because the repo already lives on GitHub (`.github/` present).
Blocks: R12, R13, R14.

### Q3 Staging target
Gap: AC3 says "deploy to staging" with no target.
Options: (a) Render; (b) Fly.io; (c) university VM behind the campus VPN.
Suggested default: (a), lowest ceremony for a PoC before SSO lands.
Blocks: R13.

### Q4 Admin role in S1
Gap: Subtask FND-04 names menu for "student / instructor" only, but SCRUM-16 adds admin as a test account.
Options: (a) three roles in the menu from day one; (b) only student + instructor in S1, admin added later.
Suggested default: (b), because no admin screens exist in S1.
Blocks: R6, R7.

### Q5 Shared error format shape
Gap: FND-05 requires a shared error format but not its shape.
Options: (a) RFC 7807 (`application/problem+json`); (b) custom `{code, message, details}`; (c) GraphQL-style errors array.
Suggested default: (a), interoperable and well documented.
Blocks: R9.

### Q6 Startup time SLO for health check
Gap: R4 needs a concrete number.
Options: (a) 5 s; (b) 10 s; (c) no bound for S1.
Suggested default: (b), generous enough for cold-start and still useful in CI.
Blocks: R4.

### Q7 OpenAPI completeness bar for Gate 1
Gap: AC1 says "every endpoint" but S1 has only a subset of planned endpoints.
Options: (a) only S1 endpoints fully specified now, later sprints append; (b) all planned endpoints stubbed now with 501 responses; (c) full specification up front for every sprint.
Suggested default: (a), avoids speccing features whose shape may still change.
Blocks: R2.

## Dependencies
- Blocks every other S1 story (SCRUM-16, 19, 21, 25, 30) and later-sprint stories that import this schema/contract.
- Pulls from SCRUM-4 (parent epic Foundation & QA). No upstream dependencies within SCRUM.

## Out of scope
- Real SSO provider wiring (owned by SCRUM-17, SCRUM-18 in S2/S3).
- Production deploy (only staging is in scope).
- Observability beyond request logging (metrics/tracing not required by AC).
- Any feature logic (auth, courses, search, wishlist, review) — covered by their own stories.
