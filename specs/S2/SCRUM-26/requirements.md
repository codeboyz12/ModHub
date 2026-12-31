# SCRUM-26 [S2] กด fav เก็บวิชาที่สนใจ และดูลิสต์ที่เก็บไว้ใน profile
Source: Jira SCRUM-26, read 2027-01-01, sprint S2 — รีวิว + Wish list (2027-01-18 → 2027-02-14)
Parent epic: SCRUM-8 Wish list
Also read: the team meeting of 2026-12-24 (GitHub issue #29), which decided that the wishlist needs a sign-in. The table comes from SCRUM-25 (Sprint 1, `docs/erd.md` → wishlists). The number of students per course comes from SCRUM-35 (S2).

## Acceptance criteria (as written)
- AC1: กด fav/unfav บนการ์ดวิชาได้ ไม่เก็บซ้ำ
- AC2: เห็นลิสต์และลบวิชาออกจาก profile ได้
- AC3: การ์ดแสดงจำนวนคนที่ wish แบบตัวเลขรวม
- AC4: ลบ wishlist ทีละวิชา (student id + course id) ไม่ลบทั้ง list

## Subtasks (as written)
- WISH-01 (SCRUM-75) · Fav toggle button on course card — UI
- WISH-02 (SCRUM-76) · Wishlist section in my profile (list of wished courses, remove button) — UI
- WISH-03 (SCRUM-77) · Show basic wishlist stats on card (how many students wished it) — UI. Note: the total only
- WISH-04 (SCRUM-78) · POST add course to wishlist — API
- WISH-05 (SCRUM-79) · GET my wishlist — API
- WISH-06 (SCRUM-80) · DELETE remove course from wishlist — API. Note: the spreadsheet said "Post delete"; DELETE is suggested
- WISH-07 (SCRUM-81) · Add course to wishlist (check course exists, ignore duplicates) — Backend
- WISH-08 (SCRUM-82) · Remove course from wishlist — Backend
- WISH-09 (SCRUM-83) · Get wishlist with course details — Backend
- WISH-11 (SCRUM-85) · Insert wishlist row (student id + course id) — Database
- WISH-12 (SCRUM-86) · Select wishlist by student id — Database
- WISH-13 (SCRUM-87) · Delete wishlist row by student id + course id — Database. Note: the spreadsheet said "by student id" only, which would delete the whole list

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | WHEN a signed-in student favs a course, THE SYSTEM SHALL add the course to their wishlist. | AC1, WISH-01, WISH-04, WISH-07, WISH-11 |
| R2 | WHEN a student favs a course that is already in their wishlist, THE SYSTEM SHALL keep a single entry and answer as if it were added. | AC1, WISH-07 |
| R3 | IF a student favs a course that does not exist, THEN THE SYSTEM SHALL respond `404` and add nothing. | WISH-07 |
| R4 | WHEN a student unfavs a course, or removes it from their wishlist page, THE SYSTEM SHALL remove that course only and keep the rest of their list. | AC1, AC2, AC4, WISH-02, WISH-06, WISH-08, WISH-13 |
| R5 | WHEN a student removes a course that is not in their wishlist, THE SYSTEM SHALL change nothing and answer as if it were removed. | AC4, WISH-08 |
| R6 | WHEN a student opens their wishlist, THE SYSTEM SHALL list every course in it with its code, Thai and English name, credits and sections, most recently added first. `[pending Q3]` | AC2, WISH-02, WISH-05, WISH-09, WISH-12 |
| R7 | WHILE a student is signed in, THE SYSTEM SHALL show on every course card and course page whether the course is in their wishlist. `[pending Q4]` | AC1, WISH-01 |
| R8 | IF a caller who is not signed in favs, unfavs or reads a wishlist, THEN THE SYSTEM SHALL respond `401` and change nothing. | issue #29 |
| R9 | IF a signed-in user who is not a student favs, unfavs or reads a wishlist, THEN THE SYSTEM SHALL respond `403` and change nothing. `[pending Q1]` | `docs/erd.md` (the endpoint checks the role) |
| R10 | WHEN a visitor who is not signed in presses the fav button, THE SYSTEM SHALL take them to sign in and bring them back to the same page. `[pending Q2]` | AC1, WISH-01, issue #29 |
| R11 | THE SYSTEM SHALL show on each course card the number of students who have the course in their wishlist, as one total. `[pending Q5]` | AC3, WISH-03 |
| R12 | WHEN a student favs or unfavs a course, THE SYSTEM SHALL update the fav state and the total on the cards of that course without a page reload. | AC1, AC3, WISH-01, WISH-03 |
| R13 | THE SYSTEM SHALL let a student read and change only their own wishlist, and never return another student's list, `student_id` or identity. | AC2, AGENTS.md (privacy) |

## Open questions
### Q1 Who may keep a wishlist
Gap: The story says "นักศึกษา", and `docs/erd.md` says the endpoint checks the role, but the role rule is not written down.
Options: (a) students only; instructors and admins get `403`; (b) every signed-in user.
Suggested default: (a), because the total on the card (AC3) means "students interested", and instructors adding courses would inflate it.
Blocks: R9.

### Q2 What a visitor sees on the fav button
Gap: Issue #29 says the wishlist needs a sign-in but not what a visitor sees on a card.
Options: (a) the heart is shown; pressing it goes to sign in and comes back; (b) the heart is hidden for visitors; (c) the heart is shown greyed out with a hint.
Suggested default: (a), because it tells visitors the feature exists, and SCRUM-16 already brings a user back with `redirect_to`.
Blocks: R10.

### Q3 Order of the wishlist and where it lives
Gap: AC2 says "ใน profile". The Sprint 1 student menu already has a "Wishlist" item that goes to `/wishlist` (`frontend/src/app/menu.ts`), and there is no profile page.
Options: (a) the existing `/wishlist` page, most recently added first; (b) a new profile page with a wishlist section; (c) `/wishlist`, ordered by course code.
Suggested default: (a), because the menu item exists, and a student usually looks for what they just saved.
Blocks: R6.

### Q4 Where the fav button appears
Gap: AC1 says "บนการ์ดวิชา" only.
Options: (a) on every course card (search results and the wishlist page) and on the course page; (b) on search result cards only.
Suggested default: (a), because a student often decides on the course page, and the same card component is reused.
Blocks: R7.

### Q5 Showing a total of zero, and who sees the total
Gap: AC3 says the card shows the total, but not what a card with no saves shows. Who may see the total at all is SCRUM-35 Q1.
Options: (a) show "0 คนสนใจ"; (b) show nothing until at least one student saved it; (c) show the number with no label.
Suggested default: (b), because a row of zeros on new courses looks broken, and a first save makes the number appear.
Blocks: R11.

### Q6 Courses outside the student's programme
Gap: ADR 0005 hides courses that are not open to a student's programme in search, but a student can still open such a course by its address and fav it.
Options: (a) allow it: the wishlist is a private note; (b) refuse with `404`, as if the course did not exist.
Suggested default: (a), because nothing breaks and it keeps one rule for every course.
Blocks: none; it decides one `404` case.

### Q7 A limit on the size of a wishlist
Gap: Nothing limits how many courses a student may save.
Options: (a) no limit in S2; (b) at most 100 courses, then `400`.
Suggested default: (a), because a department has fewer than 100 electives, so a limit would never be reached.
Blocks: none.

## Dependencies
- SCRUM-25 (S1, done): the `wishlists` table with the primary key (`student_id`, `course_id`), an index on `course_id`, cascade when a student is deleted, restrict when a course is deleted.
- SCRUM-16 (S1, done): sign-in, roles and `redirect_to`.
- SCRUM-19 and SCRUM-21 (S1, done): the course card and the course page that get the fav button.
- SCRUM-35 (S2): the total per course on the card (AC3, WISH-03 depends on FB-05). Plan the two stories together; the contract task of one should cover both.
- SCRUM-27 (S3): the timetable works without a sign-in, so it must not depend on the wishlist (issue #29).
- SCRUM-36 (S4): instructors see the totals through `/feedback/wishlist`, aggregate only.

## Out of scope
- The count endpoint itself (SCRUM-35).
- Adding wishlist courses to the timetable (SCRUM-27, S3).
- Sharing a wishlist with other students, notes on saved courses, or notifications.
