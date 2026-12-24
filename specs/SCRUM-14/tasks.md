# Tasks: SCRUM-14

[ ] T1  Write the contract base: shared components, /health, /auth/*, /instructor/ping
        Covers R2 R9   Role backend   Size M   Jira SCRUM-38
        Done when `uvx openapi-spec-validator docs/api/openapi.yaml` passes, every operation lists its success response and Problem errors with `x-roles`, and `docs/adr/0002-error-format.md` is committed
[ ] T2  Add the course endpoints to the contract: /courses/search, /courses/departments, /courses/{course_id}
        Covers R2      Role backend   Size M   Needs T1   Jira SCRUM-38
        Done when the validator passes and the parameters, schemas and error codes match design §3
[ ] T3  Draw the ERD for all core tables
        Covers R1      Role backend   Size S   Jira SCRUM-37
        Done when `docs/erd.md` renders on GitHub with the seven tables of design §4, each with PK, FKs, columns and owning story, and architecture §3.5 is updated
[ ] T4  Scaffold the backend: config, database session, /health, contract tests
        Covers R1 R2 R3 R4   Role backend   Size M   Needs T1 T2 T3   Jira SCRUM-39
        Done when `uv run pytest` passes `tests/contract` and `tests/health`, `uv run ruff check .` is clean, and ADR 0001 is committed
[ ] T5  Add Alembic, the extensions baseline migration and the migrate command   (Ask first: migration)
        Covers R5      Role backend   Size S   Needs T4   Jira SCRUM-39
        Done when `test_migrate.py::test_reports_applied_count` and `::test_single_head` pass against PostgreSQL
[ ] T6  Add the shared problem-document errors and the validation helper
        Covers R9 R10  Role backend   Size M   Needs T4   Jira SCRUM-41
        Done when `tests/shared/test_errors.py` and `tests/shared/test_validation.py` pass, including the check against the contract `Problem` schema
[ ] T7  Log one structured line per request
        Covers R11     Role backend   Size S   Needs T4   Jira SCRUM-41
        Done when `tests/shared/test_request_log.py` passes
[ ] T8  Scaffold the frontend: Vite, router, query client, generated types, API client, MSW
        Covers R2 R3   Role frontend  Size M   Needs T1   Jira SCRUM-40
        Done when `npm run lint`, `typecheck`, `test` and `build` pass, and `npm run gen:api` leaves `schema.d.ts` unchanged
[ ] T9  Build the app shell with the role-based menu
        Covers R6 R7 R8 R15   Role frontend  Size M   Needs T8   Jira SCRUM-40
        Done when `AppShell.test.tsx` passes for anonymous, student, instructor and admin, and `npm run dev:mock` shows each menu
        Figma: bottom bar style https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-2132 and colours, type and spacing https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-9193. The links stay as in design.md §2
[ ] T10 Add the CI pipeline: lint, unit, contract and acceptance jobs   (Ask first: .github)
        Covers R12 R14   Role backend   Size M   Needs T4 T8   Jira SCRUM-42
        Done when the T10 pull request shows each job passing on its own line and `tests/repo/test_ci_workflow.py` passes
[ ] T11 Add the local stack: Compose, Dockerfiles, Caddy, README, stack-smoke job   (Ask first: docker-compose.yml, proxy, .github)
        Covers R3 R4   Role backend   Size M   Needs T5 T8 T10   Jira SCRUM-39 SCRUM-42
        Done when `stack-smoke` passes in CI (health 200 through Caddy within 10 s on a clean checkout) and ADR 0003 is committed
[ ] T12 Deploy to Render staging after CI passes on main   (Ask first: .github; needs Render services and secrets)
        Covers R13 R14   Role backend   Size M   Needs T11   Jira SCRUM-42
        Done when the first run on `main` shows the staging URL in the job summary, the smoke step sees `version` equal to the commit SHA, `test_deploy_needs_every_other_job` passes, and ADR 0004 is committed
[ ] T13 Show the logo only to visitors and add ตาราง to the public links
        Covers R8 R15 R16 R17   Role frontend  Size S   Needs T9   Jira: needs a new subtask, SCRUM-40 is Done
        Done when `AppShell.test.tsx` passes for a visitor, student, instructor and admin
        Figma: top bar of a signed-in user https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-2132

Start together: T1, T3
Parallel after T1: T2 (backend), T8 (frontend)
Parallel after T4: T5, T6, T7
After T4 and T8: T10. After T8: T9. After T9: T13.
Frontend of SCRUM-16, 19 and 21 can start after T2 and T8, against MSW mocks.
Critical path: T1 → T2 → T4 → T5 → T11 → T12 (T4 can be written while T2 is in review; only the merge waits)
If T8 merges before T2, the T2 pull request also runs `npm run gen:api` and commits the regenerated types.
Acceptance tests for R1 to R17: tester, in tests/acceptance/SCRUM-14/
Branches: feat/SCRUM-14/T1 … feat/SCRUM-14/T13
