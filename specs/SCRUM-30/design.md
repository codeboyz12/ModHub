# Design: SCRUM-30 Review table with a hidden student id

Status: for Gate 2. Every open question was answered on 2026-12-23. Inputs: `requirements.md`, `docs/erd.md`.

Answers this design is built on (2026-12-23):

| Question | Answer | Task |
|---|---|---|
| Q1 rating | (a) whole number 1 to 5 | T1 |
| Q2 repeat reviews | (a) one per student and course, a later write replaces it | T1 |
| Q3 text length | (b) 2,000 characters | T1 |
| Q4 on delete | (b) student set to null, course restricted | T1 |
| Q5 hidden flag | (b) not now | none |
| Q6 timestamp | (a) `timestamptz` | T1 |

## 1. Approach
One migration and one model, plus one function that turns a review into its public form. Every later story that returns a review uses that function, so the student id is dropped in one place. No endpoint ships here: SCRUM-31 adds the first one. Requirements say `review`, `user` and `course`; the tables are `reviews`, `users` and `courses`.

## 2. Changes by layer
| File | Change | Task |
|---|---|---|
| `backend/migrations/versions/` | One revision: `reviews` | T1 |
| `backend/app/reviews/models.py`, `__init__.py` | `Review` | T1 |
| `docs/erd.md` | `reviews` changes from proposed to decided | T1 |
| `backend/app/reviews/service.py`, `__init__.py` | `to_public_review(fields)`: copies only `review_id`, `course_id`, `rating`, `review_text`, `created_at` and `updated_at`. If `student_id` is among the fields, it is dropped and a warning is logged | T2 |
| `backend/tests/contract/test_privacy.py` | No schema in the contract has a `student_id` property | T2 |

## 3. Contract
No change. The privacy test reads the contract, so it also covers the endpoints of later sprints.

## 4. Data
**Ask first: schema change.** `reviews` as in `docs/erd.md`, with a check on `rating`, `varchar(2000)` and a unique (`student_id`, `course_id`). `course_id` also has an index of its own, for reading the reviews of one course (SCRUM-31): the unique index starts with `student_id`, so it does not serve that.

PostgreSQL treats nulls as different, so several reviews whose student was deleted can stay on one course. That is what R8 needs.

## 5. Errors
| Requirement | Condition | Result |
|---|---|---|
| R3 | `student_id` reaches the public form | dropped, one warning without the value |
| R3 | a public field is missing | `KeyError` naming the field, no value of the review in the error |
| R4 | rating outside 1 to 5 | check violation |
| R5 | text over 2,000 characters | database error, nothing written |
| R7 | delete a course that has reviews | foreign key violation, the course stays |

## 6. Security and privacy
- `student_id` never appears in a response or a log. The warning of R3 gives the review id only.
- `Review.__repr__` leaves out `student_id`, so an error message cannot leak it.

## 7. Tests by requirement
| Req | Test | Level | Task |
|---|---|---|---|
| R1, R4, R5 | `backend/tests/reviews/test_models.py` (defaults, one review per pair, rating 0 and 6 refused, 2,001 characters refused) | integration | T1 |
| R6 | same file, `::test_table_exists_after_migration` | integration | T1 |
| R7 | same file, `::test_deleting_a_reviewed_course_is_refused` | integration | T1 |
| R8 | same file, `::test_deleting_the_student_keeps_the_review` | integration | T1 |
| R2 | `backend/tests/contract/test_privacy.py::test_no_schema_has_student_id` (no schema and no query, path, header or cookie parameter) | unit | T2 |
| R3 | `backend/tests/reviews/test_public_review.py` (field dropped, one warning, value not in the log) | unit | T2 |

## 8. Alternatives considered
**Middleware that removes `student_id` from every response.** Rejected: it would hide the bug instead of fixing it, and it would parse every response.

## 9. Risks and open items
- SCRUM-25/T1 also adds a migration after SCRUM-19/T1. Whichever merges second rebases onto the new head.
- A review text can still name its author. Moderation belongs to a later story (Q5).
