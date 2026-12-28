# SCRUM-16 [S1] Login ด้วยบัญชีทดสอบ (mock) แล้วระบบรู้ว่าเป็นนักศึกษาหรืออาจารย์
Source: Jira SCRUM-16, read 2026-12-20, sprint S1 — วางฐาน + ค้นหาวิชาได้ (2026-12-21 → 2027-01-17)
Parent epic: SCRUM-5 Auth & Roles

## Acceptance criteria (as written)
- AC1: Login/logout ด้วยบัญชีทดสอบ (student, instructor, admin) ได้
- AC2: Mock login ใช้ contract เดียวกับ SSO สลับทีหลังได้
- AC3: Role guard กัน endpoint ของอาจารย์ได้

## Subtasks (as written)
- AUTH-01 (SCRUM-44) · Login page / redirect to KMUTT SSO, logout button — UI
- AUTH-02 (SCRUM-45) · Login (SSO callback), logout, get current user + role — API
- AUTH-04 (SCRUM-47) · Session / token handling + role guard (student vs instructor) — Backend
- AUTH-05 (SCRUM-48) · Create user table (id, role, name, ...) — Database
- AUTH-07 (SCRUM-49) · Dev / mock login with test accounts (student, instructor, admin) using the same contract as SSO — Backend

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | THE SYSTEM SHALL store users in a `user` table with at minimum: id, role ∈ {`student`, `instructor`, `admin`}, name. | AUTH-05 |
| R2 | THE SYSTEM SHALL seed at least one test account per role (`student`, `instructor`, `admin`) that works through the mock-login endpoint. | AC1, AUTH-07 |
| R3 | WHEN a user submits a valid test-account identifier through the mock-login endpoint, THE SYSTEM SHALL establish a session and return the authenticated user's id, name, and role. | AC1, AUTH-07 |
| R4 | IF the submitted test-account identifier is unknown, THEN THE SYSTEM SHALL respond `401 Unauthorized` with a stable error code and no user information. | AC1, AUTH-07 |
| R5 | THE SYSTEM SHALL expose `GET /me` (or the equivalent endpoint named in the OpenAPI contract) that returns the authenticated user's id, name, and role. | AUTH-02 |
| R6 | WHILE a user is unauthenticated, IF the user requests `GET /me`, THEN THE SYSTEM SHALL respond `401 Unauthorized`. | AUTH-02 |
| R7 | WHEN an authenticated user triggers logout, THE SYSTEM SHALL invalidate the session and respond with success. | AC1, AUTH-02 |
| R8 | WHEN a logged-out user retries a protected endpoint using the invalidated session, THE SYSTEM SHALL respond `401 Unauthorized`. | AUTH-02, AUTH-04 |
| R9 | THE SYSTEM SHALL expose mock login and real SSO through the same request and response contract, so that switching providers is a configuration change only. | AC2, AUTH-07 |
| R10 | WHILE a user is unauthenticated, IF the user requests any endpoint marked instructor-only, THEN THE SYSTEM SHALL respond `401 Unauthorized`. | AC3, AUTH-04 |
| R11 | WHILE a user has role `student`, IF the user requests any endpoint marked instructor-only, THEN THE SYSTEM SHALL respond `403 Forbidden`. | AC3, AUTH-04 |
| R12 | WHILE a user has role `instructor`, THE SYSTEM SHALL permit access to endpoints marked instructor-only and continue to deny endpoints marked admin-only. | AC3, AUTH-04 |
| R13 | THE SYSTEM SHALL render a login entry point in the UI that submits credentials to the mock-login endpoint today and will redirect to KMUTT SSO without UI changes when the provider is switched. | AUTH-01 |
| R14 | WHEN an authenticated user clicks the logout button in the UI, THE SYSTEM SHALL end the session and return the user to the login entry point. | AUTH-01, AUTH-02 |
| R15 | THE SYSTEM SHALL store the programme of a student when it is known, and never return it in a response. | SCRUM-19 Q9 |

## Open questions
### Q1 Session mechanism
Gap: Neither AC nor subtasks fix the transport.
Options: (a) HttpOnly cookie session; (b) bearer token in `Authorization` header; (c) both.
Suggested default: (a), because campus SSO flows normally land in a cookie and (a) keeps mock and real on the same path.
Blocks: R3, R7, R8, R9.
**Answer (2026-12-22):** (a) HttpOnly cookie. From `specs/S1/SCRUM-14/design.md` §3.

### Q2 Session lifetime and refresh
Gap: No lifetime, idle timeout, or refresh strategy is specified.
Options: (a) 8 h absolute, no refresh; (b) 24 h absolute with sliding renewal on request; (c) short access + refresh token.
Suggested default: (a), simplest and enough for a PoC.
Blocks: R3, R7.
**Answer (2026-12-23):** (a) 8 hours, no renewal.

### Q3 Admin role scope in S1
Gap: AUTH-07 seeds admin, but no admin endpoint exists in S1.
Options: (a) seed the account only, no admin-guarded endpoint in S1; (b) add one placeholder admin endpoint to prove the guard; (c) drop admin from S1 entirely.
Suggested default: (a), minimal but keeps the contract ready.
Blocks: R2, R12 (admin branch).
**Answer (2026-12-23):** (a) seed the account only, no admin endpoint in S1.

### Q4 Test-account credentials
Gap: AUTH-07 does not state how the test accounts authenticate (any password, fixed password, no password).
Options: (a) identifier-only (pick a user from a dropdown); (b) identifier + shared fixed password; (c) identifier + per-account password from env.
Suggested default: (a), matches "dev / mock" framing and keeps the UI trivial.
Blocks: R3, R4, R13.
**Answer (2026-12-22):** (a) identifier only, picked from a list. From `specs/S1/SCRUM-14/design.md` §3.

### Q5 User identifier shape and SSO stability
Gap: AC2 says contracts must match SSO, but the user id field from KMUTT SSO is not documented here.
Options: (a) opaque string `user_id`; (b) KMUTT student_id / staff_id as id; (c) email.
Suggested default: (a), because the mapping to SSO identifiers can land when SSO wiring begins (SCRUM-17 / SCRUM-18) without changing the contract.
Blocks: R1, R3, R5.
**Answer (2026-12-22):** (a) opaque string. From `specs/S1/SCRUM-14/design.md` §3.

### Q6 Which endpoints are instructor-only in S1
Gap: AC3 requires a guard but no instructor endpoint exists yet in S1 scope.
Options: (a) mark the course-detail write endpoints (used by SCRUM-33 in S3) as instructor-only placeholders now; (b) create a dedicated `GET /me/instructor-only` probe; (c) defer until S3.
Suggested default: (b), smallest surface area that still proves the guard end-to-end.
Blocks: R10, R11, R12.
**Answer (2026-12-22):** (b) a dedicated probe, placed at `GET /instructor/ping` so it sits under the role-checked prefix. From `specs/S1/SCRUM-14/design.md` §3.

## Dependencies
- SCRUM-14: user table lives in the ERD (FND-01), migrations (FND-03), shared error format (FND-05), and OpenAPI contract (FND-02).
- Blocks every later story that requires an authenticated caller (SCRUM-26 fav, SCRUM-27 planner, SCRUM-31 review write, SCRUM-33 course CRUD, SCRUM-34 promo, SCRUM-36 instructor dashboard).
- Upstream of SCRUM-17 (SSO form) in S2 and SCRUM-18 (real SSO login) in S3: the contract defined here must survive the swap.

## Out of scope
- Real KMUTT SSO integration (SCRUM-17, SCRUM-18).
- Password reset and profile editing.
- Multi-factor auth.
- Role assignment UI.
