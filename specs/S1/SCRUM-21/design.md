# Design: SCRUM-21 Keyword search and filters

Status: for Gate 2. Every open question was answered on 2026-12-23. Inputs: `requirements.md`, `docs/api/openapi.yaml`, `docs/erd.md`, `specs/S1/SCRUM-14/design.md` §3 and §4.

Answers this design is built on (2026-12-23):

| Question | Answer | Task |
|---|---|---|
| Q2 match scope | (a) code, Thai and English name, instructor name. Not the description | T3 |
| Q6 response time | (a) 300 ms p95 on the seeded data | T6 |
| Q7 ranking | (a) exact code, then prefix, then substring, then instructor name | T3 |
| Q5 multi-select | changed 2026-12-24: several values per filter, OR within a filter, AND across filters | T1, T2, T8, T11 |
| Q8 time filter | (c) presets fill in a range the student can change; touching ranges become one | T13 |

SCRUM-19 Q9 is answered (a): a signed-in student sees only the courses open to their programme. T11 puts this in the contract and T12 adds it to the query. T11 also lets `dept`, `day` and `time` take several values (Q5).

## 1. Approach

The `search` feature owns `GET /courses/search`. One query filters, ranks and pages in PostgreSQL, using the tables of SCRUM-19. Keyword matching is a case-insensitive substring match, which suits Thai because Thai has no spaces between words. The UI keeps the search in the page URL, so a search can be shared and the back button works. The frontend needs only MSW, not the backend.

## 2. Changes by layer

### Backend (`backend/`)
| File | Change | Task |
|---|---|---|
| `app/search/params.py` | `SearchParams`, built from the shared types of SCRUM-14/T6 | T1 |
| `docs/architecture.md` | §3.4 and §4: keyword search without PyThaiNLP in Sprint 1 (see §9) | T3 |
| `app/search/repository.py` | Filter by `dept`, `day`, `time`, with total and paging (T2). Keyword match and ranking (T3) | T2, T3 |
| `app/search/service.py` | `search_courses`: passes `SearchParams` to the filter query and returns one page with the total (T2). `q` reaches it in T3 | T2, T3 |
| `app/courses/__init__.py` | Exports `Course` and `Section`, so search reads them through the feature's public module | T2 |
| `app/search/service.py`, `api.py`, `__init__.py` | The endpoint, the 501 of `mode=semantic`, cards from the `app.courses` schemas | T4 |
| `app/main.py` | Mount the search router before the courses router (SCRUM-19 design §3) | T4 |
| `app/courses/` | `GET /courses/departments`, registered before `/courses/{course_id}` | T5 |
| `app/search/api.py`, `service.py`, `repository.py` | Pass the programme of `get_optional_user` (SCRUM-16/T3) to the query | T12 |
| `migrations/versions/` | Search indexes | T6 |
| `docs/adr/` | Decision record of the embedding model | T10 |

### Frontend (`frontend/`)
| File | Change | Task |
|---|---|---|
| `src/app/router.tsx` | `/search` shows the page and checks its URL parameters | T7 |
| `src/features/search/SearchPage.tsx`, `SearchBar.tsx`, `useCourseSearch.ts` | Page, search box and the query hook | T7 |
| `src/features/search/SearchFilters.tsx`, `useDepartments.ts` | Filters for department, day and time, several choices each, as chips on their own screen like the Figma file. "บันทึก" applies the choices, the back arrow and the browser back button drop them. `filters=1` in the page URL opens the screen | T8 |
| `src/features/search/SearchFilters.tsx`, `searchParams.ts`, `timeRanges.ts` | Adjustable time ranges, joining of ranges, any valid range in the URL | T13 |
| `src/features/search/SearchResults.tsx` | Cards, paging, loading, empty and error states. Keeps `offset` in the page URL and resets to page 1 on a new search or filter change. Opening the page lists every course in order of code. A 400 asks the user to check the search only when there is a keyword or a filter; otherwise it shows the general loading error with a retry | T9 |
| `src/mocks/search.ts` | Handlers for `/courses/search` and `/courses/departments` | T7, T8 |

### Figma: what is not in Sprint 1
The Figma file covers every sprint. Its layout, colours and type are the guide; what a screen does and shows comes from the requirements and the contract. Mock data goes through MSW and only has fields the contract has. Leave these out:
- The home page with suggested courses and posts. `/` still goes to `/search`.
- The teaching style filter. The contract does not have it.
- The faculty filter. The filter is the department, as in the contract.

## 3. Contract

SCRUM-14/T2 describes `GET /courses/search` and `GET /courses/departments`. The schemas do not change.

**T11 changes `docs/api/openapi.yaml` (contract task):** the description of `GET /courses/search` says that a signed-in student gets only the courses open to their programme, `total` included, and `security` becomes optional (no session, or `sessionCookie`). `dept`, `day` and `time` become arrays sent by repeating the parameter (`style: form`, `explode: true`, the OpenAPI default), each item keeping its old rule (Q5). It also runs `npm run gen:api`.

Who sees what (R14, R15):

| Caller | Courses |
|---|---|
| Student with a programme | Open to that programme, or open to all |
| Student without a programme, instructor, admin, visitor | Every course |
| Expired or unknown session | The same as a visitor, never 401 |

Matching rules:
- `dept`, `day` and `time` each take several values: `?day=1&day=3&time=08:30-12:30`. A filter matches when one of its values matches, and every filter sent must match. A value sent twice counts once.
- `day` and `time` must hold for the same section: its day is one of the `day` values and it lies inside one of the `time` ranges. A card lists only the sections that match.
- `q` is normalised with `shared/thai_text.py` (SCRUM-19/T3), then split on spaces. Every word must match some field, so "คณิต สมชาย" finds a course by name and instructor together. A word sent twice counts once, so repeating it cannot make the query bigger.
- An instructor name matches when that instructor teaches a section of the course. With `day` or `time`, that section must also match them, so the card always lists a section of the instructor searched for (PO decision 2026-12-26, #52). A `q` that normalises to nothing, such as only zero-width characters, counts as no `q`.
- `%`, `_` and `\` in `q` are ordinary characters, not wildcards.
- Ranking looks at the whole `q`: exact code; code or name starts with it; code or name contains it; every other match. Ties are ordered by `code`, so paging is stable.

The time filter offers the three ranges of the Figma file: Morning sends `08:30-12:30`, Afternoon `12:30-16:30`, Evening `16:30-23:59`. The contract needs an end time, so "16:30 onward" ends at 23:59. The labels are in Thai (เช้า, บ่าย, เย็น and full day names), like the course card, although the Figma filter is in English.

The presets are a shortcut for a range the student can change (Q8, R16, R17). All of this happens in the frontend, before the request:
- Ranges that touch or overlap are joined. Morning + Afternoon sends `time=08:30-16:30`; Morning + Evening stays two ranges.
- Each chosen range shows a start and an end in steps of 30 minutes, and a way to remove it. The end list only offers times after the start, and its last value is 23:59. A new start at or after the end moves the end to the next step.
- A preset looks chosen while its whole range is inside a chosen range. Choosing it again removes the range it is in, and the other presets inside that range stay chosen.
- The page URL holds the joined ranges. Any valid `HH:MM-HH:MM` with its start before its end is kept; anything else is dropped.

| Section | Found with |
|---|---|
| 08:00-11:00 | Morning, with the start changed to 08:00 |
| 11:00-14:00 | Morning + Afternoon |
| 16:00-19:00 | Afternoon + Evening |

**The backend and the contract do not change.** A section must still lie inside one of the ranges sent, and T1 and T2 accept any valid range, not only the three presets.

## 4. Data

**Ask first: schema change.** T6 adds the indexes listed in `docs/erd.md`: btree on `courses.department`, `sections (day_of_week, start_time)` and `sections.instructor_id`; trigram on `courses.code`, `name_th`, `name_en` and `users.name`.

With 30 courses PostgreSQL may still read the whole table, because that is faster. The indexes matter when the data grows, so the test checks the response time and that the indexes exist, not that the planner uses them.

## 5. Errors

| Requirement | Condition | Response |
|---|---|---|
| R8 | `q` longer than 300 characters | 400 `validation_error` naming `q` |
| R9 | any `day` value outside 1 to 7, or not a number | 400 naming `day` |
| R10 | any `time` value malformed, or its start not before its end | 400 naming `time` |
| R11 | unknown `mode` | 400 naming `mode` |
| R12 | `mode=semantic` | 501 `not_implemented` |
| R3 | unknown `dept` | 200; that code matches nothing, the other `dept` values still match |

Invalid parameters are checked before `mode=semantic`, so a bad request gets 400 and not 501.

## 6. Security and privacy

- The endpoints are public and return no user id and no programme.
- `q` may contain a person's name: it is never logged (SCRUM-14 design §6).
- `q` always reaches SQL as a bound parameter.

## 7. Tests by requirement

| Req | Test | Level | Task |
|---|---|---|---|
| R1 | `backend/tests/search/test_search_api.py::test_accepts_every_parameter`, `::test_no_parameters_lists_every_course` | integration | T4 |
| R2 | `backend/tests/search/test_keyword.py` (code, Thai name, English name in any case, instructor, wildcard characters, ranking) | integration | T3 |
| R3 | `backend/tests/search/test_filters.py` (each filter, several values of one filter, two filters together, day and time on one section, stable paging, total) | integration | T2 |
| R3 | `frontend/src/features/search/SearchFilters.test.tsx` (each choice changes the URL on save, two values of one filter both reach it) | component | T8 |
| R16 | `frontend/src/features/search/timeRanges.test.ts` (touching and overlapping ranges join, separate ranges stay, removing a preset) | unit | T13 |
| R16, R17 | `SearchFilters.test.tsx` (Morning + Afternoon sends one range, a changed start reaches the URL and the request) | component | T13 |
| R3 | `backend/tests/courses/test_departments.py` (only departments with a course, sorted) | integration | T5 |
| R4 | `test_keyword.py::test_keyword_and_filters_together` | integration | T3 |
| R5 | `test_search_api.py::test_items_match_course_card` | integration | T4 |
| R2 | `frontend/src/features/search/SearchPage.test.tsx` (submit sends `q`, URL restores the search) | component | T7 |
| R5, R6, R7 | `frontend/src/features/search/SearchResults.test.tsx` (cards, empty, loading, error, next page) | component | T9 |
| R8, R9, R10, R11 | `backend/tests/search/test_params.py` | unit | T1 |
| R8 to R12 | `test_search_api.py` (400 names the parameter, semantic is 501) | integration | T4 |
| R13 | `backend/tests/search/test_performance.py` (indexes exist, p95 of 100 searches under 300 ms on the seeded data) | integration | T6 |
| R14, R15 | `backend/tests/search/test_visibility.py` (one test per row of the table in §3, `total` included) | integration | T12 |
| R14 | `backend/tests/contract/test_openapi.py` stays green after the change | unit | T11 |
| R3 | `test_openapi.py::test_course_search_filters_take_several_values` | unit | T11 |

AC4 is the T10 spike. Acceptance tests in `tests/acceptance/SCRUM-21/` belong to the tester.

## 8. Alternatives considered

1. **PyThaiNLP word splitting in Sprint 1** (architecture §4). Rejected for now: it is a new dependency, and splitting can miss a partly typed word. Substring matching finds it. Reconsider with SCRUM-23.
2. **Similarity ranking with `pg_trgm`.** Rejected for now (Q7): harder to explain at UAT. The trigram indexes still speed up substring matching.
3. **Filter by start time only** (Q8 a). Rejected by the team: 11:00-14:00 would count as a morning class for a student who is only free until 12:30.
4. **Join touching ranges in the backend.** Rejected: it changes the contract, and an API caller can already send the joined range.
5. **Search while typing.** Rejected: more requests and no requirement asks for it. The search runs on submit.

## 9. Risks and open items

- **The 300 ms test may be unstable on a CI runner.** If it is, report it. Do not loosen it.
- **Differs from the architecture (accepted 2026-12-23):** `docs/architecture.md` §3.4 and §4 say keyword search uses PyThaiNLP tokens. T3 updates both sections.
- **`GET /courses/departments` is not filtered by programme.** With one department in the pilot this changes nothing.
- **Until T13 merges, T8 alone does not find a section that crosses two presets.** T13 should follow T8 in the same sprint.
- **An 08:00 class needs one more step.** Morning starts at 08:30 as in Figma, so the student changes the start to 08:00. Check the presets against the real timetable of the Mathematics department.
- **T10 may need new Python packages.** Run the spike outside `backend/pyproject.toml`; only the ADR is merged. Adding the chosen package belongs to SCRUM-22 (Ask first).
- **T8 and T9 both edit `SearchPage.tsx`.** T7 creates it with a place for each, so the conflicts stay small.
