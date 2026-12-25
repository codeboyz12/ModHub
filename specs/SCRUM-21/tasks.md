# Tasks: SCRUM-21

[ ] T1  Validate the search parameters
        Covers R1 R8 R9 R10 R11   Role backend   Size S   Needs SCRUM-14/T6   Jira SCRUM-66
        Done when `tests/search/test_params.py` passes
[ ] T2  Query courses by department, day and time, with paging
        Covers R3      Role backend   Size M   Needs SCRUM-19/T1   Jira SCRUM-70
        Done when `tests/search/test_filters.py` passes
[ ] T3  Add keyword and instructor-name matching with ranking
        Covers R2 R4   Role backend   Size M   Needs T2 SCRUM-19/T3   Jira SCRUM-67
        Done when `tests/search/test_keyword.py` passes
[ ] T4  Expose GET /courses/search
        Covers R1 R5 R8 R9 R10 R11 R12   Role backend   Size M   Needs T1 T3 SCRUM-19/T2   Jira SCRUM-65
        Done when `tests/search/test_search_api.py` passes and the response matches `SearchResponse` in the contract
[ ] T5  Expose GET /courses/departments
        Covers R3      Role backend   Size S   Needs SCRUM-19/T2   Jira SCRUM-65
        Done when `tests/courses/test_departments.py` passes
[ ] T6  Add the search indexes and measure the response time   (Ask first: migration)
        Covers R13     Role backend   Size S   Needs T4 SCRUM-19/T5   Jira SCRUM-72
        Done when `tests/search/test_performance.py` and `test_migrate.py::test_single_head` pass
[ ] T7  Build the search page with the search bar
        Covers R1 R2   Role frontend  Size M   Needs SCRUM-14/T8   Jira SCRUM-62
        Done when `SearchPage.test.tsx` passes and reloading the page keeps the search
        Figma: search https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-6000
[ ] T8  Add the department, day and time filters
        Covers R3 R4   Role frontend  Size M   Needs T7   Jira SCRUM-63
        Done when `SearchFilters.test.tsx` passes
        Figma: filters https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-8390, selected filters https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-6101
[ ] T9  Show the results as course cards with loading, empty and error states
        Covers R5 R6 R7   Role frontend  Size M   Needs T7 SCRUM-19/T6   Jira SCRUM-64
        Done when `SearchResults.test.tsx` passes, and `npm run dev:mock` shows cards and pages
        Figma: results https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-6101
[ ] T10 Spike: choose the Thai embedding model (1 to 2 days, no application code)
        Covers AC4 (research, no requirement)   Role backend   Size M   Needs SCRUM-19/T5   Jira SCRUM-74
        Done when an ADR in `docs/adr/` compares at least two models on the seeded courses and records the choice and its vector size
[ ] T11 Describe the programme filter and the multi-value filters in the contract   (contract task: docs/api/openapi.yaml)
        Covers R3 R14 R15   Role backend   Size S   Needs SCRUM-14/T8   Jira SCRUM-65
        Done when `tests/contract/test_openapi.py` passes and `npm run gen:api` leaves the committed `schema.d.ts` unchanged
[ ] T12 Show a signed-in student only the courses open to their programme
        Covers R14 R15   Role backend   Size S   Needs T4 T11 SCRUM-16/T3   Jira SCRUM-70
        Done when `tests/search/test_visibility.py` passes for every caller in design §3
[ ] T13 Let the student change the time range and join touching ranges
        Covers R16 R17   Role frontend  Size M   Needs T8   Jira SCRUM-63
        Done when `timeRanges.test.ts` and `SearchFilters.test.tsx` pass, and with `npm run dev:mock` Morning + Afternoon sends `time=08:30-16:30`

Can start before any table exists: T7 (frontend), T11 (contract). After SCRUM-14/T6: T1. Parallel after T7: T8, T9. After T8: T13.
Critical path: SCRUM-19/T1 → T2 → T3 → T4 → T12
Acceptance tests for R1 to R17: tester, in tests/acceptance/SCRUM-21/
Branches: feat/SCRUM-21/T1 … feat/SCRUM-21/T13
