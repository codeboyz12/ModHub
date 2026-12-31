# SCRUM-17 [S2] ยื่นแบบฟอร์มขอเชื่อม SSO กับสำนักคอมฯ ทันทีที่มี demo
Source: Jira SCRUM-17, read 2027-01-01, sprint S2 — รีวิว + Wish list (2027-01-18 → 2027-02-14)
Parent epic: SCRUM-5 Auth & Roles
Also read: `docs/architecture.md` §3.6 (KMUTT SSO: protocol and approval time still open) and what the PO learned on 2026-12-26: KMUTT SSO runs on ADFS, and its request form ("แบบฟอร์มขอใช้บริการ ADFS") asks for the system's address (Redirect URI or Relying Party Identifier) and the claims the system wants (for example name, student ID, email).

This story is mostly work for people: preparing a demo, filling a form and getting an answer. Only what the system must have before the form is sent is written as requirements; the rest is under Out of scope. There is no IF-THEN requirement, because the story adds no input that the system must refuse.

## Acceptance criteria (as written)
- AC1: ยื่นฟอร์มแล้วพร้อม demo (ค้นหา + รีวิว)
- AC2: ได้คำตอบเรื่องระยะเวลาอนุมัติ

## Subtasks (as written)
- AUTH-06 (SCRUM-50) · Submit SSO connection request form to Computing Center (needs a working demo first) — Cross-cutting. Depends on SRCH-03 and REV-02. Note: at the meeting of 13 November the computing centre said it does not open SSO at once; the system must be developed to a certain level first, so submit the form as soon as there is a demo

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | THE SYSTEM SHALL run at a public HTTPS address where a visitor can search courses, and a signed-in student can write a review and read the reviews of a course, for the computing centre to try. `[pending Q1, Q5]` | AC1, AUTH-06 |
| R2 | THE SYSTEM SHALL have a fixed address for KMUTT SSO to send users back to after they sign in, decided before the form is sent. `[pending Q2]` | AC1, ADFS form |
| R3 | WHERE KMUTT SSO is used, THE SYSTEM SHALL ask it only for the user attributes listed in the form, and store only those it needs. `[pending Q4]` | AC1, ADFS form, AGENTS.md (privacy) |
| R4 | WHILE KMUTT SSO is not approved, THE SYSTEM SHALL keep signing users in with the mock test accounts through the same contract. | AC2, SCRUM-16 R9 |

## Open questions
### Q1 Which deployment the computing centre tries
Gap: AC1 asks for a demo, but the production VM is not set up yet, and staging uses mock sign-in (ADR 0004).
Options: (a) staging (`modhub-staging.onrender.com`) with the mock accounts, plus a short guide to sign in as a test student; (b) wait for the production VM; (c) a recorded video of staging, and staging itself.
Suggested default: (a), because staging already runs search and will run reviews once SCRUM-31 reaches it, and waiting for production delays the form.
Blocks: R1.

### Q2 The production address and the address SSO returns to
Gap: The ADFS form needs the Redirect URI or Relying Party Identifier, which is the system's real address. The production domain is not decided, and the path of the sign-in callback belongs to SCRUM-18 (S3).
Options: (a) ask the computing centre for a KMUTT subdomain in the same form, and reserve a callback path now (for example `/api/auth/sso/callback`); (b) buy a domain the team owns; (c) register the staging address first and change it later.
Suggested default: (a), because a university system is expected on a university address, and one request covers both the domain and SSO.
Blocks: R2.

### Q3 The SSO protocol
Gap: ADFS can speak OIDC, SAML 2.0 or WS-Federation, and the form may ask which one. Architecture §3.6 leaves the protocol open.
Options: (a) OIDC; (b) SAML 2.0; (c) whichever the computing centre prefers.
Suggested default: (a), because it fits a JSON API and needs the fewest moving parts, but take (c) if the computing centre supports only one. Record the choice in an ADR when the answer comes.
Blocks: R2 (the shape of the callback).

### Q4 Which attributes to ask for
Gap: The form asks for the claims the system wants. Today the system stores a name, a role and, for students, a programme (`users.programme`, which decides which courses a student sees, ADR 0005). SCRUM-20 (S3) needs to link instructors to their courses. The admin role does not come from SSO.
Options: (a) name, a stable user identifier, and whether the person is a student or staff; (b) (a) plus the student's programme or department; (c) (b) plus email and student ID.
Suggested default: (b), because the programme keeps ADR 0005 working without the registrar, and the system has no use for email or a readable student ID, which would only add personal data to protect.
Blocks: R3.

### Q5 Send the form with search only, or wait for reviews
Gap: AC1 says the demo shows search and review. The approval time is unknown (AC2), and SCRUM-18 needs SSO in S3. Reviews (SCRUM-31) reach staging only part way through S2.
Options: (a) wait until reviews work on staging, as AC1 says; (b) send the form at the start of S2 with search only, and add reviews to the demo when they are ready; (c) ask the computing centre first whether search alone is enough.
Suggested default: (c), because one question by phone or email may save weeks, and if the answer is no, (a) still holds.
Blocks: R1 (what the demo must show).

## Dependencies
- SCRUM-21 (S1, done): search on staging.
- SCRUM-31 (S2): reviews on staging, for the demo (REV-02).
- SCRUM-16 (S1, done): mock sign-in with the same contract as SSO (R4).
- SCRUM-18 (S3): real SSO sign-in, built on the answer to this story.
- SCRUM-20 (S3): which instructor teaches which course, which may change the attributes asked for in Q4.

## Out of scope
- Sending the form and getting the answer on the approval time (AC2) are actions of the team, not of the system. The answer goes into `docs/architecture.md` §3.6, and the protocol into an ADR.
- Building the SSO sign-in and its callback (SCRUM-18, S3).
- Registering the production domain and setting up the production VM.
