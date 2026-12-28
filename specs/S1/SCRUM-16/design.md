# Design: SCRUM-16 Mock login, session and role guard

Status: for Gate 2. Every open question was answered on 2026-12-23. Inputs: `requirements.md`, `docs/api/openapi.yaml`, `specs/S1/SCRUM-14/design.md` §3 to §6.

Answers this design is built on (2026-12-23):

| Question | Answer | Task |
|---|---|---|
| Q2 session lifetime | (a) 8 hours, no renewal | T3 |
| Q3 admin in S1 | (a) seed the account only, no admin endpoint | T2, T5 |
| SCRUM-19 Q9 | (a) a programme per student | T1, T2, T3 |

## 1. Approach

The backend owns sign-in. The UI only links to `GET /auth/login`, and the backend sends the browser to the mock account picker today and to KMUTT SSO later. A session is a random id in an HttpOnly cookie, and the database keeps only its hash, so logout ends it on the server (R7, R8). One FastAPI dependency checks the role, and every guarded router uses it.

## 2. Changes by layer

### Backend (`backend/`)
| File | Change | Task |
|---|---|---|
| `app/shared/db.py` | `Base`, the SQLAlchemy declarative base every model uses | T1 |
| `app/auth/models.py` | `User`, `AuthSession` | T1 |
| `migrations/versions/` | One revision: `users`, `auth_sessions` | T1 |
| `docs/erd.md` | Add `auth_sessions` | T1 |
| `app/auth/service.py`, `repository.py` | Seed accounts (T2); create, read and end a session (T3); mock sign-in and account list (T4) | T2, T3, T4 |
| `app/seed.py` | `uv run python -m app.seed`: seeds the test accounts. SCRUM-19/T5 adds the courses. Refuses to run when `APP_ENV=production` | T2 |
| `app/auth/api.py` | `/auth/me`, `/auth/logout` (T3); `/auth/login`, `/auth/mock/*` (T4) | T3, T4 |
| `app/auth/dependencies.py` | `get_current_user` and `get_optional_user` (T3), `require_role(role)` (T5). `get_optional_user` returns nothing instead of 401 when no valid session exists; public endpoints use it | T3, T5 |
| `app/auth/__init__.py` | Public surface: `router`, `get_current_user`, `get_optional_user`, `require_role`, `User`, the seed function | T1 to T5 |
| `app/shared/config.py` | `AUTH_PROVIDER` (`mock` default, or `sso`), `SSO_LOGIN_URL` (required when the provider is `sso`) | T4 |
| `app/instructor/` (`__init__`, `api`) | `GET /instructor/ping`. No service or repository: it has no logic and no data | T5 |

### Frontend (`frontend/`)
| File | Change | Task |
|---|---|---|
| `src/features/auth/MockLoginPage.tsx`, `useMockAccounts.ts`, `useMockLogin.ts` | Account picker on `/login/mock`. Signing in clears the query cache, because search results depend on the user | T6 |
| `src/app/router.tsx` | Route `/login/mock` with the `redirect_to` search parameter | T6 |
| `src/features/auth/LogoutButton.tsx`, `useLogout.ts` | Logout button. Signing out clears the query cache too | T7 |
| `src/app/AppShell.tsx` | Show the logout button next to the user's name | T7 |
| `src/mocks/` | Handlers for `/auth/mock/accounts`, `/auth/mock/login`, `/auth/logout` | T6, T7 |

The sign-in link, `useCurrentUser()` and the menu come from SCRUM-14/T9.

### Figma: what is not in Sprint 1
The Figma file covers every sprint. Its layout, colours and type are the guide; what a screen does and shows comes from the requirements and the contract. Mock data goes through MSW and only has fields the contract has. Leave these out:
- The Microsoft sign-in screens. They belong to the real KMUTT SSO (SCRUM-18). Never build a page that asks for a KMUTT email or password.
- The profile page. The sign-out button sits next to the user's name in the header.

## 3. Contract

No change. SCRUM-14/T1 already describes every endpoint:

| Endpoint | Task |
|---|---|
| `GET /auth/me`, `POST /auth/logout` | T3 |
| `GET /auth/login`, `GET /auth/mock/accounts`, `POST /auth/mock/login` | T4 |
| `GET /instructor/ping` | T5 |

R5 and R6 say `GET /me`; the contract names it `GET /auth/me`.

Provider switch (R9): with `AUTH_PROVIDER=sso`, `/auth/login` redirects to `SSO_LOGIN_URL` and both `/auth/mock/*` endpoints answer 404. `/auth/me`, `/auth/logout` and the cookie stay the same. The SSO callback belongs to SCRUM-18.

Startup checks (added in T4, 2026-12-27): the API does not start when `AUTH_PROVIDER=sso` has no http(s) `SSO_LOGIN_URL`, nor when `APP_ENV=production` runs with `AUTH_PROVIDER=mock`. `mock` is the default, so a forgotten setting would otherwise let anyone sign in as a test account in production.

## 4. Data

**Ask first: schema change.** One migration, owned by T1.

- `users`: as in `docs/erd.md`, plus `programme` text, null. It is a programme code with mock data. Null for instructors, admins and students whose programme is not known.
- `auth_sessions` is **new and not in the ERD**. The contract promises an opaque session id and R8 needs a session that stops working after logout, so the server must store it.

| Column | Type | Rules |
|---|---|---|
| `token_hash` | text | PK. SHA-256 of the cookie value. The cookie value itself is never stored |
| `user_id` | uuid | FK `users`, on delete cascade. Index |
| `expires_at` | timestamptz | created + 8 hours (Q2) |
| `created_at` | timestamptz | default `now()` |

Expired rows are ignored when read and deleted at the user's next sign-in. No cleanup job in Sprint 1.

Test accounts: `student1`, `student2`, `instructor1`, `admin1`, with invented names. The two students have different programmes, so the filter of SCRUM-21/T12 can be shown. Seeding twice changes nothing.

## 5. Errors

| Requirement | Condition | Response |
|---|---|---|
| R4 | unknown `account_id` | 401 `unknown_account`, no user data |
| R4 | missing, empty or too long `account_id` | 400 `validation_error` |
| R6, R8 | no cookie, unknown, expired or ended session | 401 `not_authenticated` |
| R9 | mock endpoint while the provider is not mock | 404 `not_found` |
| R10 | not signed in, instructor endpoint | 401 `not_authenticated` |
| R11, R12 | signed in with another role | 403 `forbidden` |
| R13 | `redirect_to` is not a path on this site | 400 `validation_error` |

## 6. Security and privacy

- Cookie `modhub_session`: `HttpOnly; Secure; SameSite=Lax; Path=/`. The value comes from `secrets.token_urlsafe(32)`.
- `external_id`, the cookie value and its hash are never logged. `external_id` is returned only as `account_id` by `/auth/mock/accounts`, where it names a test account.
- `programme` is used inside the backend only. `/auth/me` does not return it, and it is not logged.
- The role is read from the database on every request, never from the browser.
- The UI checks `redirect_to` again before it navigates, with the same rule as the contract.
- A guarded router gets `require_role` at router level, so no endpoint in it can forget the check.
- The role is checked before the path, the query and the fields of the body (added in T5, 2026-12-27). A caller without the role gets 401 or 403 for invalid values too, never 400. One exception: see broken JSON in §9.
- The 403 `detail` is a fixed text. It never says who the caller is or which role they have.

## 7. Tests by requirement

| Req | Test | Level | Task |
|---|---|---|---|
| R1 | `backend/tests/auth/test_models.py::test_role_is_checked`, `::test_external_id_is_unique` | integration | T1 |
| R2 | `backend/tests/auth/test_seed.py::test_seeds_one_account_per_role`, `::test_seed_twice_changes_nothing`, `::test_refuses_production` | integration | T2 |
| R3 | `backend/tests/auth/test_mock_login.py::test_login_sets_cookie_and_returns_user` | integration | T4 |
| R4 | same file, `::test_unknown_account_is_401_without_user_data` | integration | T4 |
| R5, R6 | `backend/tests/auth/test_session.py::test_me_returns_the_caller`, `::test_me_without_session_is_401`, `::test_expired_session_is_401` | integration | T3 |
| R7, R8 | same file, `::test_logout_clears_cookie`, `::test_old_cookie_is_401_after_logout` | integration | T3 |
| R9 | `backend/tests/auth/test_provider_switch.py` (`sso`: login redirects to the SSO URL, mock endpoints 404 even for invalid input, `/auth/me` unchanged, `::test_production_refuses_the_mock_provider`), `backend/tests/shared/test_config.py::test_sso_needs_a_login_url` | integration | T4 |
| R10, R11, R12 | `backend/tests/instructor/test_role_guard.py` (visitor 401, student 403, instructor 200, admin 403) | integration | T5 |
| R12 | same file, `::test_instructor_is_denied_on_admin_router` (a router built inside the test, because S1 has no admin endpoint) | integration | T5 |
| R10, R11 | same file, `::test_role_is_checked_before_the_query` (a router built inside the test), `::test_other_roles_are_403_without_user_data` | integration | T5 |
| R12 | same file, `::test_role_is_read_from_the_database_on_every_request` | integration | T5 |
| R13 | `frontend/src/features/auth/MockLoginPage.test.tsx` (lists accounts, signs in, goes to `redirect_to`, rejects an outside URL) | component | T6 |
| R14 | `frontend/src/features/auth/LogoutButton.test.tsx` (ends the session, shows the sign-in link again) | component | T7 |
| R15 | `test_models.py::test_programme_may_be_null`, `test_seed.py::test_students_have_different_programmes`, `test_session.py::test_me_does_not_return_the_programme` | integration | T1, T2, T3 |

Acceptance tests in `tests/acceptance/SCRUM-16/` belong to the tester.

## 8. Alternatives considered

1. **Signed cookie (JWT) without a table.** Rejected: logout could not end it on the server, which breaks R8.
2. **Keep sessions in memory.** Rejected: a restart signs everyone out, and it fails with more than one worker.
3. **A provider interface with mock and SSO classes.** Rejected for now: only one provider exists (AGENTS.md: no abstraction before a second real use). A setting is enough until SCRUM-18.

## 9. Risks and open items

- **`auth_sessions` and `users.programme` are not in the ERD yet.** T1 adds both. The migration is still an Ask first item for the backend owner.
- **`external_id` exception (accepted 2026-12-23).** `docs/erd.md` and SCRUM-14 design §6 say it is never returned, but the approved contract returns `account_id` from `/auth/mock/accounts`, and that value is the `external_id` of a test account. The exception: only while the provider is mock, where every account is invented. T4 writes it into `docs/erd.md`.
- **`Secure` cookie on `http://localhost`:** Chrome and Firefox accept it, Safari may not. Try it in T4. Do not remove `Secure`.
- **Broken JSON is a 400 before the role check (found in T5, 2026-12-27).** FastAPI reads the body before any dependency, so a body that is not valid JSON or not UTF-8 answers 400 `validation_error` even to a visitor. It shows no user data. Sprint 1 has no guarded endpoint with a body, so nothing changes now. The first story that adds one (SCRUM-33) decides whether to accept this or fix it.
