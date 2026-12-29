# Design: SCRUM-19 Course data, import, course card and detail page

Status: for Gate 2. Every open question was answered on 2026-12-23. Inputs: `requirements.md`, `docs/api/openapi.yaml`, `docs/erd.md`, `specs/S1/SCRUM-14/design.md` §3 and §4.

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
| `app/courses/schemas.py` | `SectionOut` (the contract's `Section`, renamed so it does not clash with the `Section` table), `CourseCard`, `CourseDetail` as in the contract. Search imports the card through `app.courses` | T2 |
| `app/courses/api.py`, `service.py`, `repository.py` | `GET /courses/{course_id}` | T2 |
| `app/shared/thai_text.py` | `normalize(text)`, in this order: remove zero-width characters (U+200B, U+200C, U+200D, U+2060, U+FEFF), Unicode NFC, `ํา` to `ำ` (also `ํ` + tone mark + `า` to tone mark + `ำ`, so `น ํ ้ า` becomes `น้ำ`), single spaces with no space at either end. Zero-width characters go first, so one between `ํ` and `า` cannot stop the join. Normalising twice gives the same text. Import uses it now, search in SCRUM-21/T3 | T3 |
| `app/sync/csv_source.py` | Read and check a CSV file, return rows or the first error | T3 |
| `app/courses/schemas.py`, `service.py`, `repository.py` | `upsert_courses(session, rows)`: returns counts and does not commit. `rows` are `SectionImport`, defined in `courses` so that `courses` never imports `sync`. They hold the instructor's `user_id`, never the `external_id` | T4 |
| `app/sync/service.py` | `import_csv(session, path)`: reads the file, turns each `external_id` into a `user_id`, calls `upsert_courses`. Does not commit, so the seed (T5) can call it inside its own transaction | T4 |
| `app/sync/__main__.py` | `uv run python -m app.sync <file.csv>`: opens the one transaction, prints the counts. How to use it: `README.md` | T4 |
| `app/auth/service.py`, `repository.py` | `get_instructor_ids(session)`: the `user_id` of every user with the role `instructor`, by `external_id`, exported by `app.auth` | T4 |
| `seed/courses_mth.csv`, `app/seed.py` | Demo courses, added to the seed command of SCRUM-16/T2 | T5 |
| `app/auth/service.py` | `seed_demo_people(session)`: the demo instructors and students, apart from the test accounts | T5 |
| `Dockerfile` | Copies `seed/`, so `docker compose exec api python -m app.seed` finds the file | T5 |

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
- `day_of_week` is 1 to 7 and times are `HH:MM`, as in the contract. `end_time` must be after `start_time`.
- `credits` is a whole number from 0 to 32767 (contract minimum 0, `smallint` in the ERD). `credits` and `day_of_week` take only the digits 0 to 9: no Thai digits, signs or decimals.
- The columns may come in any order. An unknown or repeated column is an error.
- The file needs at least one data row. A blank row (every value empty or spaces) is skipped, before the header too. The header is the first row that is not blank.
- No value may contain a NUL character (`\x00`), `instructor_id` included.
- Every value except `instructor_id` and `detail` goes through `thai_text.normalize`, so it is one line. A required value that is empty after this is missing. `instructor_id` is only trimmed, because it must match `users.external_id` exactly.
- `detail` keeps its line breaks. `\r\n`, `\r` and `\n` break a line, and the result uses `\n` only. Each line goes through `thai_text.normalize`, so other separators such as U+2028 become spaces. A run of blank lines becomes one blank line, and blank lines at the start and end are removed. A `detail` with nothing left is empty.
- In `programmes`, spaces around each code, empty codes and repeated codes are ignored.
- The rows of one course must agree on `name_th`, `name_en`, `detail`, `department`, `credits` and `programmes` (compared after normalising, `programmes` as a set).
- A section (`code` and `section_no`) may appear only once in the file.
- Quotes follow the CSV rules: a value with a comma, quote or line break is wrapped in `"`, and a `"` inside it is written `""`.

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
- A course or section that is in the database but not in the file stays. The import never deletes them.
- The whole file is one transaction, owned by the caller of `import_csv`: the command or the seed. A failure at any point writes nothing.
- A course counts once, not once per row. It is updated when one of its columns or its set of programmes changed, and both move `updated_at`. A change in a section only does not count as a change of its course.
- A skipped course or section is not written, so `updated_at` of the course stays.
- An empty `name_en`, `detail` or `instructor_id` clears the stored value. An empty `programmes` removes the list, so the course is open to every programme.
- Stored rows are read in sets: the number of read queries does not depend on the size of the file.
- `uv run python -m app.seed` loads `seed/courses_mth.csv` through this import, in one transaction with the test accounts of SCRUM-16 and 17 more invented people: 10 instructors and 10 students in all. The added people are not test accounts, so the mock sign-in never lists them and refuses them.
- **Seeding again overwrites edits.** Without edits a second run changes nothing. If someone edited a course or section of the file in the database, the seed puts the values of the file back, `programmes` included. Users that exist, and courses and sections that are not in the file, stay as they are.
- The import command `app.sync` runs in every `APP_ENV`, production included, unlike `app.seed`: it is how real courses get in.

## 5. Errors

| Requirement | Condition | Response |
|---|---|---|
| R5 | no such course | 404 `course_not_found` |
| R5 | `course_id` is not a positive integer | 400 `validation_error` |
| R8 | a required column is missing | exit code 1, the header row, names the column, nothing written |
| R8 | a value cannot be read, or two rows of a course disagree | exit code 1, first bad row number and the reason, nothing written |
| R8 | `instructor_id` is not a known instructor, or is a user with another role | the same, as an invalid row |
| R8 | the file does not exist or cannot be read | exit code 1, `Cannot read <path>: <reason>`, nothing written |
| R7 | the command has no file argument, or more than one | exit code 2 and the usage line |
| R8 | the file is empty or has only blank rows | exit code 1, `row 1: file is empty`, nothing written |
| R8 | a column is unknown or repeated | exit code 1, the header row, does not name the column, nothing written |
| R8 | the header has no data row after it | exit code 1, the header row + 1, nothing written |
| R8 | a value contains a NUL character | exit code 1, that row, names the column (`<column> contains a NUL character`), never the value, nothing written |
| R8 | a row is not UTF-8 (for example saved as TIS-620) | exit code 1, first such row, nothing written |
| R8 | a row cannot be read as CSV: a quote is not closed, or a value is longer than 131072 characters | exit code 1, that row, nothing written |
| R8 | a row has more or fewer values than the header | exit code 1, that row, nothing written |
| R8 | `end_time` is not after `start_time` | exit code 1, that row, nothing written |
| R8 | a section appears twice in the file | exit code 1, the second row, nothing written |

The errors with exit code 1 are one line on stderr, without a traceback. A database error, such as no connection, is not a file error: it ends with a traceback as in `app.migrate` and `app.seed`, with the parameter values hidden.

Row numbers count from the first row of the file as row 1, as a spreadsheet shows them: a quoted value over several lines is one row, and a blank row is skipped but still counted, before the header too. Rows are checked in order and the first bad row is reported. A missing column is reported before an unknown one. In a data row, the number of values is checked first, then every value for a NUL character, in the order of the file's columns, and only then the other rules of any column. The message names the column, never the value: a file without a header has a data row where the header should be, so an unknown column is not named either.

`app/sync/csv_source.py` (T3) does not read the database. `read_csv` takes `known_instructor_ids` with no default, and T4 passes the instructor ids from `app.auth`, so the instructor check cannot be skipped by forgetting it.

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
| R7 | `backend/tests/sync/test_import.py` (first run inserts, same file again skips all, changed file updates, sections outside the file stay, an empty instructor clears, constant number of reads) | integration | T4 |
| R8 | `backend/tests/sync/test_csv_source.py` (each error of §5) | unit | T3 |
| R8 | `backend/tests/sync/test_import.py::test_bad_file_writes_nothing`, `::test_failure_halfway_writes_nothing`, `::test_command_reports_a_bad_file`, `::test_command_reports_a_missing_file` | integration | T4 |
| R9, R10 | `frontend/src/features/course_detail/CourseCard.test.tsx` (every field, "ยังไม่มีรีวิว", favourite slot, link to the course) | component | T6 |
| R9 | `frontend/src/features/search/SearchResults.test.tsx` "one card per course" | component | SCRUM-21/T9 |
| R11, R12 | `frontend/src/features/course_detail/CourseDetailPage.test.tsx` (info, sections, both empty areas, loading, not found) | component | T7 |
| R12 | `SearchResults.test.tsx` "loading" | component | SCRUM-21/T9 |
| R13 | `backend/tests/test_seed.py` (30 courses of `MTH`, 60 sections, second run changes nothing, an edited course is overwritten, every mix of `programmes`, no instructor teaches two sections at once) | integration | T5 |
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
