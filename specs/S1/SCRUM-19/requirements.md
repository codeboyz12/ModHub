# SCRUM-19 [S1] นักศึกษาเห็นข้อมูลวิชา GenEd/LNG และเปิดดูรายละเอียดแต่ละวิชาได้
Source: Jira SCRUM-19, read 2026-12-20; acceptance criteria read again 2026-12-24. Sprint S1 — วางฐาน + ค้นหาวิชาได้ (2026-12-21 → 2027-01-17)
Parent epic: SCRUM-6 Course Data
Scope change 2026-12-23: the courses are department electives, starting with the Mathematics department, not GenEd/LNG (`docs/architecture.md` §1). The title and subtasks below keep the Jira wording. R13 changed, Q9 added and answered (R14). R6 moves out of Sprint 1 (Q1). Needs Gate 1 approval.

## Acceptance criteria (as written)
- AC1: มีตารางวิชา + section (department, day, time, credits)
- AC2: Import ข้อมูลวิชาจากไฟล์ CSV ได้ (การดึงจากทะเบียนย้ายไป SCRUM-150)
- AC3: มีการ์ดวิชาและหน้ารายละเอียดวิชา
- AC4: มี seed data สำหรับ demo
- AC5: เก็บได้ว่าวิชาเปิดให้สาขาไหนลง ถ้าไม่ระบุคือเปิดทุกสาขา

## Subtasks (as written)
- CRS-01 (SCRUM-51) · Create course + course-section tables (code, name, detail, department, instructor, day, time, credits) — Database
- CRS-03 (SCRUM-53) · Import / sync courses + sections from registrar API (CSV import as PoC fallback) — Backend
- CRS-05 (SCRUM-55) · Get course detail by course id (with sections) — API
- CRS-06 (SCRUM-56) · Reusable course card (code, name, instructor, day/time, rating, fav-button slot) — UI
- CRS-07 (SCRUM-57) · Course detail page (info, promo posts, reviews area) — UI
- CRS-08 (SCRUM-58) · Seed demo data (GenEd courses, instructors, students) for dev & PoC — Backend

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | THE SYSTEM SHALL store courses with at minimum: course_id, code, name, detail, department, credits. | AC1, CRS-01 |
| R2 | THE SYSTEM SHALL store course sections with at minimum: section_id, course_id, instructor, day_of_week, start_time, end_time. | AC1, CRS-01 |
| R3 | THE SYSTEM SHALL expose a course-list endpoint that returns courses with the fields required to render a course card (code, name, instructor name of a representative section, day/time, rating slot). | CRS-05, CRS-06 |
| R4 | THE SYSTEM SHALL expose a course-detail endpoint `GET /courses/{course_id}` that returns the course fields plus every section belonging to that course. | AC3, CRS-05 |
| R5 | IF the requested `course_id` does not exist, THEN THE SYSTEM SHALL respond `404 Not Found` with a stable error code. | CRS-05 |
| R6 | WHEN an admin runs the documented import command against the registrar source, THE SYSTEM SHALL upsert courses and sections and report counts of inserted, updated, and skipped rows. | AC2, CRS-03 |
| R7 | WHEN an admin runs the documented import command against a CSV file, THE SYSTEM SHALL upsert courses and sections from the file and report the same counts. | AC2, CRS-03 |
| R8 | IF the CSV is malformed (missing required column or unparsable row), THEN THE SYSTEM SHALL reject the import before any write and return the first invalid row number and the reason. | AC2, CRS-03 |
| R9 | WHEN a student opens the course list page, THE SYSTEM SHALL render one course card per course containing code, name, instructor, day/time, rating slot, and a fav-button slot. | AC3, CRS-06 |
| R10 | WHEN a student opens a course card, THE SYSTEM SHALL navigate to the course detail page for that course. | AC3, CRS-06, CRS-07 |
| R11 | WHEN a student opens the course detail page, THE SYSTEM SHALL render the course info, a list of sections, a placeholder area for promo posts, and a placeholder area for reviews. | AC3, CRS-07 |
| R12 | WHILE the course-detail or course-list request is in flight, THE SYSTEM SHALL render a loading state in the relevant area. | CRS-06, CRS-07 |
| R13 | THE SYSTEM SHALL ship a seed script that loads at least 30 elective courses of the Mathematics department with representative sections and instructor rows, loadable from a single documented command. | AC4, CRS-08 |
| R14 | THE SYSTEM SHALL store which programmes each course is open to, where a course without any programme is open to all. | AC5, Q9 |

## Open questions
### Q1 Registrar source for S1
Gap: AC2 names the registrar API with CSV as a fallback, but the registrar integration is not yet authorised (ties to SCRUM-17 SSO form in S2).
Options: (a) CSV only in S1, add the registrar API in S2 as a separate story; (b) build both paths in S1; (c) build a seam, implement only CSV for S1.
Suggested default: (c), because CRS-03 already names CSV as the PoC fallback — one importer with two sources behind an interface is cheap.
Blocks: R6, R7.
**Answer (2026-12-23):** (c) CSV only in S1. The registrar source comes in a later sprint, so R6 is not delivered in S1.

### Q2 Seed data size and content for demo
Gap: CRS-08 says "seed demo data" without a count.
Options: (a) 10 courses × 2 sections, 5 instructors, 5 students; (b) 30 courses × 2 sections, 10 instructors, 10 students; (c) match the real term list once available.
Suggested default: (b), enough to exercise filters and ranking in SCRUM-21.
Blocks: R13.
**Answer (2026-12-23):** (b) 30 courses with 2 sections each, 10 instructors, 10 students.

### Q3 Time and day representation
Gap: CRS-01 names day and time, but their shape is undefined. Search and planner stories depend on this.
Options: (a) ISO day of week (1–7) + `HH:MM` 24-hour local times; (b) Thai day abbreviations (`จ.`, `อ.`, …) + `HH:MM`; (c) minutes-from-midnight integers.
Suggested default: (a), easiest to validate and sort; the UI can localise.
Blocks: R2, R6, R7, R9.
**Answer (2026-12-22):** (a) ISO day 1–7 and `HH:MM` 24-hour. From `specs/S1/SCRUM-14/design.md` §3.

### Q4 Bilingual course names
Gap: KMUTT courses have Thai and English names. The schema does not say whether both are stored.
Options: (a) single `name` column that holds whichever is authoritative; (b) separate `name_th` and `name_en` columns; (c) JSON `{th, en}`.
Suggested default: (b), because SCRUM-21 wants searches that work in either language.
Blocks: R1, R9.
**Answer (2026-12-22):** (b) `name_th` and `name_en`. From `specs/S1/SCRUM-14/design.md` §3.

### Q5 Instructor relationship
Gap: Section carries `instructor` but the field type is not fixed — free text or FK to the user table.
Options: (a) FK to `user.id` where that user has role `instructor`; (b) free-text name for S1, FK later; (c) both (FK + cached name).
Suggested default: (a), avoids the later migration and allows SCRUM-33 (instructor CRUD) to reuse the same reference.
Blocks: R2, R6, R7.
**Answer (2026-12-23):** (a) foreign key to the user.

### Q6 Rating slot behaviour in S1
Gap: CRS-06 renders a rating slot, but the review feature does not land until S2 (SCRUM-31). The S1 review table (SCRUM-30) exists but has no data.
Options: (a) show rating as "—" when no reviews exist; (b) hide the rating slot when no reviews; (c) compute an average from the (empty) review table so the plumbing is live.
Suggested default: (a), visible placeholder keeps the card layout stable.
Blocks: R3, R9.
**Answer (2026-12-22):** changed: `average_rating` is `null` and `review_count` is 0; the UI shows "ยังไม่มีรีวิว", never 0. From `specs/S1/SCRUM-14/design.md` §3.

### Q7 Promo posts and reviews placeholders on detail page
Gap: AC3 requires both placeholders but their eventual data owners sit in later sprints (SCRUM-34 promo in S4, SCRUM-31 review in S2).
Options: (a) empty-state message in each area; (b) static mock content in each area for demo; (c) hide areas until their feature ships.
Suggested default: (a), least likely to mislead the UAT viewers.
Blocks: R11.
**Answer (2026-12-23):** (a) an empty-state message in each area.

### Q8 Import authorisation
Gap: CRS-03 does not say who runs the import.
Options: (a) a developer-only CLI command, never exposed via HTTP; (b) a protected API endpoint behind an admin guard.
Suggested default: (a), keeps the PoC simple and avoids expanding the admin role.
Blocks: R6, R7.
**Answer (2026-12-22):** (a) command line only, no HTTP endpoint in S1. From `specs/S1/SCRUM-14/design.md` §3.

### Q9 Which courses a student can see
Gap: the team decided on 2026-12-23 that a student sees the courses they can register for. No table stores the student's programme or the programmes a course is open to, and the contract makes the course list and course detail public.
Options: (a) store a programme per student and a list of open programmes per course, filled with mock data, and filter the list for signed-in students; visitors see every course; (b) same data, but the list requires sign-in; (c) no filter in the pilot, because every seeded course belongs to one department.
Suggested default: (a), it meets the decision and keeps the public pages of the approved contract.
Blocks: R1, R3, R4, R9, R13. Also affects SCRUM-16 (student programme) and SCRUM-21 (search results).
**Answer (2026-12-23):** (a) a programme per student and a list of open programmes per course, with mock data. A signed-in student sees only the courses open to their programme; everyone else sees every course. See R14, SCRUM-16 R15 and SCRUM-21 R14, R15.

## Dependencies
- SCRUM-14: course/section tables live in the ERD (FND-01), migrations (FND-03), shared error format (FND-05), OpenAPI contract (FND-02), app shell (FND-04).
- SCRUM-16: user table and role assignment (CRS-08 seeds students and instructors; CRS-01 FKs instructor to user per Q5).
- SCRUM-30: the review table whose aggregated rating feeds R3/R9 lives in this sprint but has no data until S2 (SCRUM-31).
- Blocks SCRUM-21 search (needs the course + section schema and the seed data), SCRUM-25 wishlist (FK target), SCRUM-27 planner, SCRUM-33 course CRUD, SCRUM-34 promo, SCRUM-36 instructor dashboard.

## Out of scope
- Writing reviews or promo posts (SCRUM-31 in S2, SCRUM-34 in S4).
- Instructor CRUD of courses (SCRUM-33 in S3).
- Wishlist action on the card (SCRUM-26 in S2) — only the slot ships here.
- Embedding/vector-index population for semantic search (SCRUM-22 / SCRUM-23 in S2/S3). The SPIKE lives in SCRUM-21.
