# Design: SCRUM-19 Course data, import, course card and detail page

Status: for Gate 2. Every open question was answered on 2026-12-23. Inputs: `requirements.md`, `docs/api/openapi.yaml`, `docs/erd.md`, `specs/SCRUM-14/design.md` §3 and §4.

Answers this design is built on (2026-12-23):

| Question | Answer | Task |
|---|---|---|
| Q1 registrar source | (c) CSV only in S1. **R6 is not delivered in S1**, see §9 | T3, T4 |
| Q2 seed size | (b) 30 courses with 2 sections each, 10 instructors, 10 students | T5 |
| Q5 instructor | (a) foreign key to `users` | T1, T4 |
| Q7 promo and review areas | (a) an empty-state message in each | T7 |
| Q9 which courses a student sees | (a) a programme per student and open programmes per course, mock data. The list is filtered for a signed-in student, visitors see every course | T1, T3, T4, T5, SCRUM-21/T11, SCRUM-21/T12 |

## 1. Approach

The `courses` feature owns the course tables and the detail endpoint. A `sync` feature reads a CSV file, checks every row first, then hands clean rows to `courses`, which writes them in one transaction. The demo data is a CSV file loaded through the same import, so there is one way to write courses. The UI builds one course card that search reuses, and a detail page, both against MSW.

## 2. Changes by layer

### Backend (`backend/`)
| File | Change | Task |
|---|---|---|
| `app/courses/models.py`, `migrations/versions/` | `Course`, `Section`, `CourseProgramme` and their revision | T1 |
| `docs/adr/0005-course-visibility.md`, `docs/architecture.md` §7 | Record the answer of Q9 | T1 |
| `app/courses/schemas.py` | `Section`, `CourseCard`, `CourseDetail` as in the contract. Search imports the card through `app.courses` | T2 |
| `app/courses/api.py`, `service.py`, `repository.py` | `GET /courses/{course_id}` | T2 |
| `app/shared/thai_text.py` | `normalize(text)`: Unicode NFC, `ํา` to `ำ`, no zero-width characters, single spaces. Import uses it now, search in SCRUM-21/T3 | T3 |
| `app/sync/csv_source.py` | Read and check a CSV file, return rows or the first error | T3 |
| `app/courses/service.py`, `repository.py` | `upsert_courses(rows)`: one transaction, returns counts | T4 |
| `app/sync/service.py`, `app/sync/__main__.py` | `uv run python -m app.sync <file.csv>` | T4 |
| `app/auth/service.py` | Look up instructor ids by `external_id`, exported by `app.auth` | T4 |
| `seed/courses_mth.csv`, `app/seed.py` | Demo courses, instructors and students, added to the seed command of SCRUM-16/T2 | T5 |

### Frontend (`frontend/`)
| File | Change | Task |
|---|---|---|
| `src/features/course_detail/CourseCard.tsx`, `formatSection.ts` | Course card, Thai day names and time range. Exported by `index.ts` for search | T6 |
| `src/mocks/courses.ts` | Demo courses of the Mathematics department and the `/courses/{course_id}` handler | T6 |
| `src/features/course_detail/CourseDetailPage.tsx`, `useCourse.ts` | Detail page with loading, not-found and error states | T7 |
| `src/app/router.tsx` | `/courses/$courseId` shows the page instead of the placeholder | T7 |

The folder is `course_detail`, as in `AGENTS.md`. The empty `src/features/courses/` folder is removed in T6.

### Figma: what is not in Sprint 1
The Figma file covers every sprint. Its layout, colours and type are the guide; what a screen does and shows comes from the requirements and the contract. Mock data goes through MSW and only has fields the contract has. Leave these out:
- "เพิ่มลงในตาราง" and the time conflict sheets (SCRUM-27).
- The favourite action and its count (SCRUM-26, SCRUM-35). Only the empty slot ships.
- Posts and reviews. Each area shows its empty message (Q7).
- Tags such as No Exam and Group Work, learning outcomes, grading, seats and room. The contract and the ERD do not have them.
- The GEN course examples. Use courses of the Mathematics department.

## 3. Contract

No change. `GET /courses/{course_id}` is in SCRUM-14/T2. The course list of R3 is `GET /courses/search` without parameters, built in SCRUM-21/T4 with the card schema of T2.

In Sprint 1 `average_rating` is always `null` and `review_count` is 0, because no review can be written yet. SCRUM-31 fills them.

**Route order matters:** `/courses/search` and `/courses/departments` must be registered before `/courses/{course_id}`. Otherwise "search" is read as a course id and answers 400.

### CSV format
UTF-8 with or without BOM, one row per section. Course columns repeat on each of its rows.

`code, name_th, name_en, detail, department, credits, programmes, section_no, instructor_id, day_of_week, start_time, end_time`

- `name_en`, `detail`, `programmes` and `instructor_id` may be empty; the header must still have them.
- `programmes` lists the codes the course is open to, separated by `;`. Empty means every programme. An import replaces the list of the course.
- `instructor_id` is the login id of an instructor (`users.external_id`).
- `day_of_week` is 1 to 7 and times are `HH:MM`, as in the contract.

## 4. Data

**Ask first: schema change.** T1 adds `courses` and `sections` as in `docs/erd.md`, and turns `instructor_id` from proposed to decided. It also adds a new table to the ERD:

| `course_programmes` column | Type | Rules |
|---|---|---|
| `course_id` | bigint | PK part, FK `courses`, on delete cascade |
| `programme` | text | PK part. The same codes as `users.programme` |

A course without a row is open to every programme (R14).

Import rules:
- A course is matched by `code`, a section by `code` and `section_no`.
- Counts are given separately for courses and sections: inserted, updated, skipped (nothing changed).
- A section that is in the database but not in the file stays. The import never deletes.

## 5. Errors

| Requirement | Condition | Response |
|---|---|---|
| R5 | no such course | 404 `course_not_found` |
| R5 | `course_id` is not a positive integer | 400 `validation_error` |
| R8 | a required column is missing | exit code 1, names the column, nothing written |
| R8 | a value cannot be read, or two rows of a course disagree | exit code 1, first bad row number and the reason, nothing written |
| R8 | `instructor_id` is not a known instructor | the same, as an invalid row |

Row numbers count from the header as row 1, as a spreadsheet shows them. The message names the column, never the value.

## 6. Security and privacy

- The import is a command for developers (Q8). There is no HTTP endpoint.
- `instructor_id` of the CSV is an `external_id`: never returned, logged or printed.
- Demo students and instructors have invented names. Never put real student data in the seed file.
- Responses contain the instructor's name only, never a user id.

## 7. Tests by requirement

| Req | Test | Level | Task |
|---|---|---|---|
| R1, R2 | `backend/tests/courses/test_models.py` (unique code, day 1 to 7, end after start, sections deleted with the course) | integration | T1 |
| R3 | `backend/tests/search/test_search_api.py::test_no_parameters_lists_every_course` | integration | SCRUM-21/T4 |
| R4 | `backend/tests/courses/test_course_detail.py::test_returns_every_section` | integration | T2 |
| R5 | same file, `::test_unknown_course_is_404`, `::test_bad_id_is_400` | integration | T2 |
| R6 | Not delivered in S1 (Q1) | none | none |
| R7 | `backend/tests/sync/test_import.py` (first run inserts, same file again skips all, changed file updates) | integration | T4 |
| R8 | `backend/tests/sync/test_csv_source.py` (each error of §5) | unit | T3 |
| R8 | `backend/tests/sync/test_import.py::test_bad_file_writes_nothing` | integration | T4 |
| R9, R10 | `frontend/src/features/course_detail/CourseCard.test.tsx` (every field, "ยังไม่มีรีวิว", favourite slot, link to the course) | component | T6 |
| R9 | `frontend/src/features/search/SearchResults.test.tsx` "one card per course" | component | SCRUM-21/T9 |
| R11, R12 | `frontend/src/features/course_detail/CourseDetailPage.test.tsx` (info, sections, both empty areas, loading, not found) | component | T7 |
| R12 | `SearchResults.test.tsx` "loading" | component | SCRUM-21/T9 |
| R13 | `backend/tests/test_seed.py` (30 courses of `MTH`, 60 sections, second run changes nothing) | integration | T5 |
| R14 | `test_models.py::test_course_programmes`, `test_csv_source.py::test_reads_programmes`, `test_import.py::test_import_replaces_programmes` | integration | T1, T3, T4 |

Acceptance tests in `tests/acceptance/SCRUM-19/` belong to the tester.

## 8. Alternatives considered

1. **A source interface with CSV and registrar classes** (Q1 suggests one). Rejected: only one source exists. `upsert_courses(rows)` is the seam, and the registrar reader will return the same rows.
2. **Seed with Python code instead of a CSV.** Rejected: it would be a second way to write courses, and it would not test the import.
3. **Free-text instructor name.** Rejected (Q5): SCRUM-33 needs to know which user owns a course.

## 9. Risks and open items

- **Only the list is filtered (Q9).** `GET /courses/{course_id}` stays public and opens any course, because a visitor can see it anyway.
- **The programme codes are mock data.** The registrar has not confirmed that it can provide them.
- **R6 (registrar API) is not built in Sprint 1** (Q1). It needs a later story.
- **Instructors in registrar data** probably come as names, not login ids. SCRUM-20 links them. Until then such rows need an empty `instructor_id`.
- **A section meets once a week.** Check with the first real file (SCRUM-14 design §9).
- **T3 is parsing only**, so it can start before the tables exist.
