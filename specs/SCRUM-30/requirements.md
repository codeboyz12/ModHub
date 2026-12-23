# SCRUM-30 [S1] ตาราง review ที่เก็บ student_id แบบซ่อนไว้
Source: Jira SCRUM-30, read 2026-12-20, sprint S1 — วางฐาน + ค้นหาวิชาได้ (2026-12-21 → 2027-01-17)
Parent epic: SCRUM-10 Review

## Acceptance criteria (as written)
- AC1: ตาราง review (course_id, review_text, rating, timestamp) เก็บ student_id ไว้ภายใน ไม่แสดงออกไป

## Subtasks (as written)
- REV-10 (SCRUM-110) · Create review table (course_id, review_text, rating, timestamp + student_id kept hidden) — Database

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | THE SYSTEM SHALL provide a `review` table with columns: `review_id` (primary key), `course_id` (foreign key to `course.course_id`), `student_id` (foreign key to `user.id`, server-internal), `rating`, `review_text`, `created_at` (timestamp with default = now). | AC1, REV-10 |
| R2 | THE SYSTEM SHALL mark `student_id` as server-internal so that no HTTP response body built by any endpoint includes `student_id` for a review row. | AC1, REV-10 |
| R3 | IF any API serialiser attempts to include `student_id` in a review response, THEN THE SYSTEM SHALL omit the field and emit a warning in the server log. | AC1, REV-10 |
| R4 | THE SYSTEM SHALL enforce that `rating` is an integer from 1 to 5. | REV-10 |
| R5 | THE SYSTEM SHALL enforce a maximum length on `review_text` of 2,000 characters at the database level. | REV-10 |
| R6 | WHEN the migration that creates the `review` table is applied, THE SYSTEM SHALL complete without error and the migration tool shall report the new table. | REV-10 |
| R7 | WHEN a course referenced by `course_id` is deleted, THE SYSTEM SHALL apply the documented referential-integrity rule to the matching review rows. | REV-10, Q4 |
| R8 | WHEN a user referenced by `student_id` is deleted, THE SYSTEM SHALL apply the documented referential-integrity rule that preserves review content but detaches the student identity. | REV-10, Q4 |

## Open questions
### Q1 Rating scale
Gap: AC1 names `rating` but not its range or type.
Options: (a) integer 1–5 (whole stars); (b) integer 1–10; (c) decimal 0.5–5.0 (half stars).
Suggested default: (a), simplest to validate and to render.
Blocks: R4.
**Answer (2026-12-23):** (a) whole number 1 to 5.

### Q2 Can a student review one course more than once?
Gap: No uniqueness rule is given.
Options: (a) one review per (`student_id`, `course_id`), later writes replace; (b) one per pair, later writes rejected; (c) multiple allowed (each stands on its own).
Suggested default: (a), matches typical review UX and keeps history clean once SCRUM-31 ships.
Blocks: R1 (constraint shape).
**Answer (2026-12-23):** (a) one per student and course, a later write replaces it.

### Q3 Maximum review text length
Gap: AC1 and REV-10 do not cap `review_text`.
Options: (a) 500 chars; (b) 2 000 chars; (c) 10 000 chars.
Suggested default: (b), long enough for a thoughtful review, short enough to render in a list without truncation rules.
Blocks: R5.
**Answer (2026-12-23):** (b) 2,000 characters.

### Q4 Referential integrity on user and course deletion
Gap: REV-10 keeps `student_id` internal but does not say what happens when the student or course is deleted. The privacy rule (AC1) prefers keeping the content while removing the identity.
Options: (a) `ON DELETE CASCADE` on both; (b) `ON DELETE SET NULL` on `student_id` (preserve review, break link), `ON DELETE RESTRICT` on `course_id`; (c) soft-delete columns on review instead of relying on FK rules.
Suggested default: (b), matches the privacy rule and defers hard choices to a future moderation story.
Blocks: R1, R7, R8.
**Answer (2026-12-23):** (b) student set to null, course restricted.

### Q5 Moderation / visibility flag
Gap: Instructor dashboard (SCRUM-36, S4) reads reviews. Nothing says whether a review can be hidden.
Options: (a) add `is_hidden boolean default false` now; (b) defer until moderation is a real story.
Suggested default: (b), YAGNI until the instructor dashboard asks for it.
Blocks: none in S1.
**Answer (2026-12-23):** (b) not in S1.

### Q6 Timestamp timezone and precision
Gap: `timestamp` is unspecified.
Options: (a) `timestamptz` storing UTC; (b) local `timestamp`; (c) epoch integer.
Suggested default: (a), avoids ambiguity in later analytics.
Blocks: R1.
**Answer (2026-12-23):** (a) `timestamptz`, stored in UTC.

## Dependencies
- SCRUM-14: migrations and ERD (FND-01, FND-03).
- SCRUM-16: `user` table (AUTH-05) as FK target for `student_id`.
- SCRUM-19: `course` table (CRS-01) as FK target for `course_id`.
- Blocks SCRUM-31 (write review, S2), SCRUM-32 (eligibility check — student must have passed the course, S3), SCRUM-36 (instructor-facing anonymous reviews, S4). All of those ride on this schema and the privacy rule set here.

## Out of scope
- Any HTTP endpoint that reads or writes reviews (SCRUM-31 in S2).
- Eligibility enforcement that only lets a student review a course they have passed (SCRUM-32 in S3).
- Instructor view and aggregation of reviews (SCRUM-36 in S4).
- Moderation, reporting, flagging.
