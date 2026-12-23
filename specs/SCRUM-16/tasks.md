# Tasks: SCRUM-16

[ ] T1  Create the users and auth_sessions tables   (Ask first: migration, new table in the ERD)
        Covers R1 R7 R8 R15   Role backend   Size M   Needs SCRUM-14/T5   Jira SCRUM-48
        Done when `tests/auth/test_models.py` and `test_migrate.py::test_single_head` pass, and `docs/erd.md` shows `auth_sessions` and `users.programme`
[ ] T2  Seed the test accounts with `uv run python -m app.seed`
        Covers R2 R15  Role backend   Size S   Needs T1   Jira SCRUM-49
        Done when `tests/auth/test_seed.py` passes, including the second run and the production refusal
[ ] T3  Add sessions, GET /auth/me and POST /auth/logout
        Covers R5 R6 R7 R8 R15   Role backend   Size M   Needs T1 SCRUM-14/T6   Jira SCRUM-45 SCRUM-47
        Done when `tests/auth/test_session.py` passes
[ ] T4  Add GET /auth/login and the mock provider endpoints
        Covers R3 R4 R9   Role backend   Size M   Needs T2 T3   Jira SCRUM-45 SCRUM-49
        Done when `tests/auth/test_mock_login.py` and `tests/auth/test_provider_switch.py` pass, and `docs/erd.md` states the `external_id` exception (design §9)
[ ] T5  Add the role guard and GET /instructor/ping
        Covers R10 R11 R12   Role backend   Size S   Needs T3   Jira SCRUM-47
        Done when `tests/instructor/test_role_guard.py` passes for visitor, student, instructor and admin
[ ] T6  Build the mock login page at /login/mock
        Covers R13     Role frontend  Size M   Needs SCRUM-14/T9   Jira SCRUM-44
        Done when `MockLoginPage.test.tsx` passes, and `npm run dev:mock` signs in as each role
        Figma: welcome screen https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-8330. The account picker has no design yet: keep it simple
[ ] T7  Add the logout button to the app shell
        Covers R14     Role frontend  Size S   Needs SCRUM-14/T9   Jira SCRUM-44
        Done when `LogoutButton.test.tsx` passes and the public menu returns after logout
        Figma: only the look of the sign-out row https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-8035. The profile page itself is not in Sprint 1

Parallel after T1: T2, T3. After T3: T5. After SCRUM-14/T9: T6, T7 (against MSW, no backend needed).
Critical path: T1 → T3 → T4
Acceptance tests for R1 to R15: tester, in tests/acceptance/SCRUM-16/
Branches: feat/SCRUM-16/T1 … feat/SCRUM-16/T7
