# Design: SCRUM-25 Wishlist table

Status: for Gate 2. Every open question was answered on 2026-12-23. Inputs: `requirements.md`, `docs/erd.md`.

Answers this design is built on (2026-12-23):

| Question | Answer |
|---|---|
| Q1 on delete | (b) cascade for the student, restrict for the course |
| Q2 indexes | `course_id` only. The primary key starts with `student_id`, so it already serves lookups by student. This is option (b) without a duplicate index, and matches the ERD |
| Q3 primary key | (a) the pair (`student_id`, `course_id`) |
| Q4 timestamp | (a) `timestamptz` |

## 1. Approach
One migration and one model. No endpoint: SCRUM-26 adds the first one. Requirements say `wishlist`, `user` and `course`; the tables are `wishlists`, `users` and `courses` (ERD naming rule).

## 2. Changes by layer
| File | Change |
|---|---|
| `backend/migrations/versions/` | One revision: `wishlists` |
| `backend/app/wishlist/__init__.py`, `models.py` | `Wishlist` |
| `docs/erd.md` | `wishlists` changes from proposed to decided |

## 3. Contract
No change.

## 4. Data
**Ask first: schema change.** `wishlists` as in `docs/erd.md`: `student_id`, `course_id`, `created_at` default `now()`, index on `course_id`.

## 5. Errors
| Requirement | Condition | Result |
|---|---|---|
| R3 | the same pair twice | unique violation, the table is unchanged |
| R6 | delete a course that is in a wishlist | foreign key violation, the course stays |

## 6. Security and privacy
`student_id` never leaves the backend. No endpoint reads this table in Sprint 1.

## 7. Tests by requirement
All in `backend/tests/wishlist/test_models.py`, integration, T1.

| Req | Test |
|---|---|
| R1 | `::test_created_at_defaults_to_now` |
| R2, R3 | `::test_duplicate_pair_is_rejected` |
| R4 | `::test_table_exists_after_migration` |
| R5 | `::test_deleting_the_student_deletes_the_rows` |
| R6 | `::test_deleting_a_saved_course_is_refused` |

## 8. Alternatives considered
**A `wishlist_id` key plus a unique pair.** Rejected: no other table points to a wishlist row.

## 9. Risks and open items
- SCRUM-30/T1 also adds a migration after SCRUM-19/T1. Whichever merges second rebases onto the new head.
- The database does not check that the user is a student. SCRUM-26 checks the role in the endpoint.
