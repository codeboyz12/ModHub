# 0005 Course visibility: programmes per student and per course

Status: Accepted, 2026-12-23 (SCRUM-19 Q9, architecture §7 item 8). Recorded in SCRUM-19 T1.

## Context
The team decided on 2026-12-23 that a student should see the courses they can register for. Until then nothing stored the student's programme or the programmes a course is open to. The contract makes course search and course detail public, and the team meeting of 2026-12-24 (GitHub issue #29) confirmed that search, filters and course detail need no sign-in. A visitor has no programme, so a filter can only apply to a signed-in student. The registrar has not confirmed that it can provide programme data.

## Decision
- A student has one programme code: `users.programme`, null when it is not known (SCRUM-16 R15).
- A course lists the programmes it is open to in `course_programmes`, one row per programme. **A course without any row is open to every programme** (SCRUM-19 R14).
- Search filters the list for a signed-in student with a known programme: only courses open to that programme, or open to every programme (SCRUM-21 R14). Everyone else gets every matching course (SCRUM-21 R15).
- `GET /courses/{course_id}` is not filtered. A visitor can open any course, so hiding one from a signed-in student would protect nothing.
- Programme codes are server-internal: no response or log contains them.
- In Sprint 1 the codes are mock data: the import CSV has a `programmes` column (SCRUM-19 design §3), and the seed fills it.

## Consequences
- The search query of SCRUM-21 T12 adds one condition: the course has no programme row, or has a row with the student's programme.
- The import replaces the programme list of a course on every run, so the CSV stays the only source.
- A student whose programme is not known sees every course, like a visitor. That keeps the pilot usable while programme data is incomplete.
- When the registrar provides real programme data, only the import changes. The tables and the filter stay.

## Alternatives considered
- **The list requires sign-in** (Q9 option b): rejected. It breaks the public pages of the approved contract and the decision of issue #29.
- **No filter in the pilot** (Q9 option c): rejected. Every seeded course belongs to one department today, but the team asked for the filter, and adding it later would change search results that users already know.
- **A `text[]` column on `courses`**: rejected. A table needs no array operators in queries, keeps one value per row with a primary key against repeats, and can get a plain index on `programme` if search needs one.
