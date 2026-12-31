# SCRUM-35 [S2] นับจำนวน wishlist ต่อวิชาแบบรวม (ใช้ทั้งการ์ดวิชาและหน้า feedback)
Source: Jira SCRUM-35, read 2027-01-01, sprint S2 — รีวิว + Wish list (2027-01-18 → 2027-02-14)
Parent epic: SCRUM-13 Analyze feedback
Also read: the team meeting of 2026-12-24 (GitHub issue #29), which proposed, without deciding, that everyone may see the number of students interested in a course.

## Acceptance criteria (as written)
- AC1: GET wishlist count by course id คืนแค่ตัวเลขรวม

## Subtasks (as written)
- FB-05 (SCRUM-145) · GET wishlist count by course id (aggregate only) — API. Note: students may call it too (for WISH-03), but it returns the total only
- FB-09 (SCRUM-149) · Count wishlist per course (GROUP BY) — Database

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | WHEN a caller asks for the wishlist count of a course by its id, THE SYSTEM SHALL return the number of students who have that course in their wishlist, as one whole number. | AC1, FB-05, FB-09 |
| R2 | THE SYSTEM SHALL return only that number: no `student_id`, names, dates, or list of students. | AC1, FB-05, AGENTS.md (aggregates only) |
| R3 | WHEN no student has the course in their wishlist, THE SYSTEM SHALL return 0. | AC1 |
| R4 | IF the course does not exist, THEN THE SYSTEM SHALL respond `404`. | FB-05 |
| R5 | WHEN a student adds or removes a course from their wishlist, THE SYSTEM SHALL include that change in the next count it returns. `[pending Q2]` | FB-05, FB-09 |
| R6 | THE SYSTEM SHALL let the callers agreed in Q1 read the count, and refuse everyone else before reading any data. `[pending Q1]` | FB-05, issue #29, AGENTS.md (role checks first) |
| R7 | THE SYSTEM SHALL return the counts of all the courses on one search results page within the 300 ms of SCRUM-21 R13. | FB-09, SCRUM-21 R13 |

## Open questions
### Q1 Who may read the count
Gap: FB-05 says students may call it, issue #29 proposes that visitors see it too, and `docs/architecture.md` lists `/feedback/wishlist` as an instructor endpoint, where AGENTS.md requires a role check first. These do not agree.
Options: (a) everyone, visitors included: a public count by course id, while `/feedback/wishlist` stays for instructors (SCRUM-36, S4); (b) signed-in users only; (c) instructors only, and the card shows no count.
Suggested default: (a), because the number alone identifies nobody, the card (SCRUM-26 AC3) needs it for every reader, and the instructor page can keep its own guarded endpoint.
Blocks: R6, and SCRUM-26 R11.

### Q2 How fresh the count must be
Gap: AC1 does not say whether the count may lag behind the wishlists.
Options: (a) always current: counted at each request, with the index on `wishlists.course_id` from SCRUM-25; (b) refreshed by a daily job; (c) cached for a few minutes.
Suggested default: (a), because the index makes the count cheap at this size, and a student who just saved a course expects to see the number move (SCRUM-26 R12).
Blocks: R5.

### Q3 Very small counts
Gap: The count is anonymous, but an instructor who sees "1" for a small elective might guess who saved it.
Options: (a) show the exact number; (b) show "น้อยกว่า 3" below 3.
Suggested default: (a), because a wishlist says only that a student is interested, which is not sensitive, and the story asks for the total.
Blocks: none.

## Dependencies
- SCRUM-25 (S1, done): the `wishlists` table and its index on `course_id`.
- SCRUM-26 (S2): creates the wishlist rows and shows the count on the card (WISH-03). Plan the two stories together.
- SCRUM-36 (S4): the instructor feedback page reads the totals of the instructor's courses through `/feedback/wishlist`.

## Out of scope
- The instructor feedback page and `/feedback/wishlist` (SCRUM-36, S4).
- Counts over time, trends or charts.
- Which programmes or years the interested students belong to.
