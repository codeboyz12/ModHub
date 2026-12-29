# SCRUM-21 [S1] ค้นหาวิชาด้วยคำค้นหรือชื่ออาจารย์ และกรองตามหมวด วัน เวลา
Source: Jira SCRUM-21, read 2026-12-20; acceptance criteria and SRCH-02 read again 2026-12-24. Sprint S1 — วางฐาน + ค้นหาวิชาได้ (2026-12-21 → 2027-01-17)
Parent epic: SCRUM-7 Search / Filter
Scope change 2026-12-23: the courses are department electives, starting with the Mathematics department, not GenEd (`docs/architecture.md` §1). The subtasks below keep the Jira wording; the SRCH-13 spike tests on department electives. Which courses a student sees in the results was answered in SCRUM-19 Q9 (R14, R15).

## Acceptance criteria (as written)
- AC1: มีช่องค้นหาและตัวกรอง department / day / time
- AC2: แสดงผลเป็นการ์ดวิชา มี empty/loading state
- AC3: Validate query params ได้
- AC4: Spike: เลือก embedding model ภาษาไทยเสร็จ
- AC5: นักศึกษาที่ login ค้นเจอเฉพาะวิชาที่สาขาตัวเองลงได้ คนอื่นเห็นทุกวิชา

## Subtasks (as written)
- SRCH-01 (SCRUM-62) · Search bar (keyword / instructor name / natural-language query) — UI
- SRCH-02 (SCRUM-63) · Filters (department, day of week, time) — UI
- SRCH-03 (SCRUM-64) · Course result list using course card + empty / loading states — UI
- SRCH-04 (SCRUM-65) · Get courses by searching / filtering (q, dept, day, time, mode keyword|semantic) — API
- SRCH-05 (SCRUM-66) · Validate query params (string / date / time types) — Backend
- SRCH-06 (SCRUM-67) · Keyword + instructor-name search and filter query — Backend
- SRCH-09 (SCRUM-70) · Select course / section by filter (department, day, time, instructor) — Database
- SRCH-11 (SCRUM-72) · Indexes on department / day / time / instructor — Database
- SRCH-13 (SCRUM-74) · SPIKE: pick Thai-capable embedding model + test on sample GenEd courses (1-2 days) — Backend

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | THE SYSTEM SHALL expose a course-search endpoint accepting parameters `q`, `dept`, `day`, `time`, and `mode` (`keyword` by default). | AC1, SRCH-04 |
| R2 | WHEN a student submits a keyword search, THE SYSTEM SHALL return courses whose code, name, or instructor name matches the query, case-insensitive and Thai-aware. | AC1, SRCH-01, SRCH-06 |
| R3 | WHEN a student selects one or more values for any of the filters `dept`, `day` and `time`, THE SYSTEM SHALL return only courses that match at least one selected value of every filter in use, with `day` and `time` holding for the same section. | AC1, SRCH-02, SRCH-09, Q5 |
| R4 | WHEN a keyword and one or more filters are combined, THE SYSTEM SHALL return courses that satisfy both the keyword match and the filter set. | AC1, SRCH-06 |
| R5 | THE SYSTEM SHALL return results as a list of course-card payloads containing code, name, instructor, day/time, and a rating slot. | AC2, SRCH-03 |
| R6 | WHEN a search returns zero matches, THE SYSTEM SHALL render an empty state on the result list. | AC2, SRCH-03 |
| R7 | WHILE a search request is in flight, THE SYSTEM SHALL render a loading state on the result list. | AC2, SRCH-03 |
| R8 | IF `q` is longer than 300 characters, THEN THE SYSTEM SHALL respond `400 Bad Request` naming `q` as the invalid parameter. | AC3, SRCH-05 |
| R9 | IF any `day` value is not one of the allowed day values, THEN THE SYSTEM SHALL respond `400 Bad Request` naming `day` as the invalid parameter. | AC3, SRCH-05 |
| R10 | IF any `time` value is not parseable per the agreed time format, THEN THE SYSTEM SHALL respond `400 Bad Request` naming `time` as the invalid parameter. | AC3, SRCH-05 |
| R11 | IF `mode` is not one of `keyword` or `semantic`, THEN THE SYSTEM SHALL respond `400 Bad Request` naming `mode` as the invalid parameter. | AC3, SRCH-05 |
| R12 | WHILE `mode` equals `semantic` but the semantic backend is not yet ready in S1, THE SYSTEM SHALL respond `501 Not Implemented` with a stable error code. | SRCH-04, AC4 |
| R13 | THE SYSTEM SHALL maintain database indexes on the columns used by the filters (department, day_of_week, start_time, instructor) so the course-search endpoint responds within 300 ms (p95) on the seeded dataset. | SRCH-11 |
| R14 | WHILE a student with a known programme is signed in, THE SYSTEM SHALL return only the courses open to that programme in search results. | AC5, SCRUM-19 Q9 |
| R15 | WHILE no student with a known programme is signed in, THE SYSTEM SHALL return every course that matches the search. | AC5, SCRUM-19 Q9 |
| R16 | WHEN a student chooses one or more time presets (Morning, Afternoon, Evening), THE SYSTEM SHALL fill in their time ranges and join ranges that touch or overlap into one range. | AC1, SRCH-02, Q8 |
| R17 | WHEN a student changes the start or end of a chosen time range, THE SYSTEM SHALL filter by the changed range. | AC1, SRCH-02, Q8 |

## Open questions
### Q1 Query param names and shapes
Gap: SRCH-04 names `q, dept, day, time, mode` but not their exact format.
Options: (a) `dept` as the department code (string), `day` as ISO day number 1–7, `time` as a window `HH:MM-HH:MM`; (b) `dept` as a UUID, `day` as a Thai abbreviation, `time` as a single start time; (c) one composite `filters` object as JSON.
Suggested default: (a), matches R2–R4 and is URL-friendly.
Blocks: R1, R3, R9, R10.
**Answer (2026-12-22):** (a) `dept` = department code, `day` = 1–7, `time` = `HH:MM-HH:MM`. From `specs/S1/SCRUM-14/design.md` §3.

### Q2 Match scope for keyword search
Gap: SRCH-06 says "keyword + instructor-name". The story summary adds "คำค้นหรือชื่ออาจารย์" but leaves `description/detail` undefined.
Options: (a) match against code, name (TH + EN), and instructor name; (b) also match against the course description; (c) match the course description only via semantic search later.
Suggested default: (a), avoids noisy results and defers description text to semantic search (SCRUM-23).
Blocks: R2, R4.
**Answer (2026-12-23):** (a) code, Thai and English name, and instructor name.

### Q3 Max length of `q`
Gap: SRCH-05 requires validation but no cap is given.
Options: (a) 100 chars; (b) 200 chars; (c) no cap (DB-side truncation only).
Suggested default: (a), plenty for a title or instructor name.
Blocks: R8.
**Answer (2026-12-22):** changed: 300 characters (Unicode code points), the same for `keyword` and `semantic`. From `specs/S1/SCRUM-14/design.md` §3.

### Q4 Pagination
Gap: SRCH-04 does not fix page shape.
Options: (a) offset + limit with limit default 20; (b) cursor-based; (c) no pagination for S1 (seed size is small).
Suggested default: (a), cheapest and enough for the seeded dataset; swap to cursor later if needed.
Blocks: R1, R5.
**Answer (2026-12-22):** (a) offset and limit, default 20. From `specs/S1/SCRUM-14/design.md` §3.

### Q5 Multi-select filters
Gap: Can the UI select more than one department or day?
Options: (a) single-select dropdowns in S1; (b) multi-select with OR semantics; (c) multi-select with AND semantics.
Suggested default: (a), matches "dropdown" wording in AC1.
Blocks: R3.
**Answer (2026-12-22):** (a) one value per filter. From `specs/S1/SCRUM-14/design.md` §3.
**Changed (2026-12-24):** (b) several values per filter. Values of one filter are joined with OR and filters with AND, and `day` and `time` still hold for the same section. The query repeats the parameter: `?day=1&day=3&time=08:30-12:30`. Asked by the frontend reviewer in PR #14, because students are often free on several days. Approved by the Product Owner.

### Q6 Response-time SLO for the seed dataset
Gap: SRCH-11 adds indexes but with no target.
Options: (a) 300 ms p95 on 30 courses × 2 sections; (b) 800 ms p95; (c) no number for S1.
Suggested default: (a), easy to hit and makes the indexes meaningful at UAT.
Blocks: R13.
**Answer (2026-12-23):** (a) 300 ms p95 on the seeded data.

### Q7 Default ranking in keyword mode
Gap: SRCH-06 does not name a ranking.
Options: (a) exact code match first, then name prefix, then name substring, then instructor-name substring; (b) Postgres `tsrank` / `pg_trgm` similarity; (c) alphabetical by code.
Suggested default: (a), transparent and easy to explain at UAT; (b) can come once the dataset grows.
Blocks: R2.
**Answer (2026-12-23):** (a) exact code, then prefix, then substring, then instructor name.

### Q8 Time filter when classes do not fit the presets
Gap: classes start and end at many times. With three fixed ranges a section such as 08:00-11:00 or 11:00-14:00 is in no range, so the time filter never finds it (SCRUM-151, GitHub issue #24).
Options: (a) filter by start time only; (b) the student types the free time; (c) the presets fill in a range that the student can change, and touching ranges become one; (d) match any overlap.
Suggested default: (a), the least work.
Blocks: R16, R17.
**Answer (2026-12-24):** (c), decided in the team meeting (GitHub issues #24 and #29). The matching rule and the contract stay as they are.

## Dependencies
- SCRUM-14: OpenAPI contract (FND-02), shared validation and error format (FND-05), app shell (FND-04), migrations (FND-03).
- SCRUM-19: course + section schema and seed data; the course-card component from CRS-06.
- SCRUM-74 (SPIKE): decides the embedding model that SCRUM-22 (S2) will index and SCRUM-23 (S3) will serve. R12 keeps the `semantic` branch wired but inert.

## Out of scope
- Semantic search path (SCRUM-23, S3) and the embedding index (SCRUM-22, S2) — only the mode parameter + `501` shim ships in S1.
- Hybrid keyword + semantic ranking (SCRUM-24, Backlog).
- The embedding spike SRCH-13 is a decision, not a requirement; its output is an ADR in `docs/adr/`.
- Autocomplete, recent-search list, saved filters.
