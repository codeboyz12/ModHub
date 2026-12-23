# SCRUM-25 [S1] ตาราง wishlist ไว้ก่อน เพื่อให้ feature อื่นอ้างถึงได้
Source: Jira SCRUM-25, read 2026-12-20, sprint S1 — วางฐาน + ค้นหาวิชาได้ (2026-12-21 → 2027-01-17)
Parent epic: SCRUM-8 Wish list

## Acceptance criteria (as written)
- AC1: ตาราง wishlist (student_id, course_id, created_at) มี unique pair

## Subtasks (as written)
- WISH-10 (SCRUM-84) · Create wishlist table (student_id, course_id, created_at; unique pair) — Database

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | THE SYSTEM SHALL provide a `wishlist` table with columns: `student_id` (foreign key to `user.id`), `course_id` (foreign key to `course.course_id`), `created_at` (timestamp with default = now). | AC1, WISH-10 |
| R2 | THE SYSTEM SHALL enforce a unique constraint on the pair (`student_id`, `course_id`). | AC1, WISH-10 |
| R3 | IF an insert attempts a duplicate (`student_id`, `course_id`) pair, THEN THE SYSTEM SHALL reject the insert with a constraint-violation error and leave the table unchanged. | WISH-10 |
| R4 | WHEN the migration that creates the `wishlist` table is applied, THE SYSTEM SHALL complete without error and the migration tool shall report the new table. | WISH-10 |
| R5 | WHEN a user referenced by `student_id` is deleted, THE SYSTEM SHALL apply the documented referential-integrity rule to the matching wishlist rows. | WISH-10, Q1 |
| R6 | WHEN a course referenced by `course_id` is deleted, THE SYSTEM SHALL apply the documented referential-integrity rule to the matching wishlist rows. | WISH-10, Q1 |

## Open questions
### Q1 On-delete behaviour for foreign keys
Gap: WISH-10 does not name the ON DELETE rule for either FK.
Options: (a) `ON DELETE CASCADE` for both `student_id` and `course_id`; (b) `CASCADE` for student, `RESTRICT` for course (protect catalogue integrity until a formal course-delete flow exists); (c) `SET NULL` on both and allow orphans.
Suggested default: (b), lets a student's rows disappear with them while blocking accidental course deletes before SCRUM-33's instructor delete flow is agreed.
Blocks: R5, R6.
**Answer (2026-12-23):** (b) cascade for the student, restrict for the course.

### Q2 Does an index on `(student_id)` or `(course_id)` land in S1?
Gap: SCRUM-35 (S2) will count wishlist per course and SCRUM-26 (S2) will read a student's wishlist, but WISH-10 does not call out supporting indexes.
Options: (a) only the primary key / unique pair, add single-column indexes when the reading feature arrives; (b) add indexes on `student_id` and `course_id` now; (c) add only `course_id` now (anticipating the count aggregation).
Suggested default: (b), cheap at this data size and avoids a second migration before SCRUM-26 lands.
Blocks: none in S1 directly; informs the migration shape.
**Answer (2026-12-23):** (b) both lookups are indexed: `student_id` by the primary key, `course_id` by its own index.

### Q3 Primary key
Gap: AC1 lists columns but does not name the PK.
Options: (a) composite PK (`student_id`, `course_id`); (b) surrogate `wishlist_id` with a unique constraint on the pair; (c) no PK, rely on the unique pair only.
Suggested default: (a), matches the uniqueness rule naturally.
Blocks: R2.
**Answer (2026-12-23):** (a) the pair (`student_id`, `course_id`).

### Q4 Timestamp timezone and precision
Gap: `created_at` is unspecified.
Options: (a) `timestamptz` storing UTC; (b) `timestamp` storing Asia/Bangkok local; (c) epoch integer.
Suggested default: (a), avoids ambiguity when the analytics in SCRUM-35 start grouping by day.
Blocks: R1.
**Answer (2026-12-23):** (a) `timestamptz`, stored in UTC.

## Dependencies
- SCRUM-14: migrations and ERD (FND-01, FND-03).
- SCRUM-16: `user` table (AUTH-05) as FK target for `student_id`.
- SCRUM-19: `course` table (CRS-01) as FK target for `course_id`.
- Blocks SCRUM-26 (fav action, S2) and SCRUM-35 (wishlist count, S2). Those stories ride on this table.

## Out of scope
- Any HTTP endpoint that reads or writes the wishlist (SCRUM-26 in S2).
- Aggregated counts per course (SCRUM-35 in S2).
- Instructor-facing dashboards that quote wishlist interest (SCRUM-36 in S4).
- Analytics, exports, notifications.
