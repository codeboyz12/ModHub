# Tasks: SCRUM-19

[ ] T1  Create the courses, sections and course_programmes tables   (Ask first: migration)
        Covers R1 R2 R14   Role backend   Size M   Needs SCRUM-16/T1   Jira SCRUM-51
        Done when `tests/courses/test_models.py` and `test_migrate.py::test_single_head` pass, and `docs/erd.md` marks `instructor_id` decided and shows `course_programmes`, and ADR 0005 is committed
[ ] T2  Add the course schemas and GET /courses/{course_id}
        Covers R3 R4 R5   Role backend   Size M   Needs T1 SCRUM-14/T6   Jira SCRUM-55
        Done when `tests/courses/test_course_detail.py` passes and the response matches `CourseDetail` in the contract
[ ] T3  Read and check the course CSV, with Thai text normalisation
        Covers R8 R14  Role backend   Size M   Needs SCRUM-14/T4   Jira SCRUM-53
        Done when `tests/sync/test_csv_source.py` and `tests/shared/test_thai_text.py` pass
[ ] T4  Import the CSV with `uv run python -m app.sync <file.csv>`
        Covers R7 R8 R14   Role backend   Size M   Needs T1 T3   Jira SCRUM-53
        Done when `tests/sync/test_import.py` passes, including the second run and the bad file that writes nothing
[ ] T5  Seed the demo courses of the Mathematics department
        Covers R13 R14 Role backend   Size S   Needs T4 SCRUM-16/T2   Jira SCRUM-58
        Done when `tests/test_seed.py` passes with 30 courses and 60 sections, some open to one programme only
[ ] T6  Build the course card
        Covers R9 R10  Role frontend  Size M   Needs SCRUM-14/T8   Jira SCRUM-56
        Done when `CourseCard.test.tsx` passes and `index.ts` exports `CourseCard`
        Figma: card https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-6101
[ ] T7  Build the course detail page
        Covers R10 R11 R12   Role frontend  Size M   Needs T6   Jira SCRUM-57
        Done when `CourseDetailPage.test.tsx` passes for loaded, loading and not found, and `npm run dev:mock` opens a course
        Figma: details tab https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-6612, posts tab https://www.figma.com/design/ZB0FjVSpYp95WUeGe8XnNd/Untitled?node-id=10-6854

Can start before any table exists: T3 (backend), T6 (frontend). Parallel after T1: T2, T4 (T4 also needs T3).
Critical path: T1 → T4 → T5
R3 and the list part of R9 and R12 finish in SCRUM-21/T4 and SCRUM-21/T9. R6 has no task in S1 (Q1). Q9 is delivered by R14 here and by SCRUM-21/T11 and T12.
Acceptance tests for R1 to R14: tester, in tests/acceptance/SCRUM-19/
Branches: feat/SCRUM-19/T1 … feat/SCRUM-19/T7
