# SCRUM-31 [S2] เขียนรีวิวและให้ดาววิชาแบบไม่ระบุชื่อ และอ่านรีวิวของคนอื่นได้
Source: Jira SCRUM-31, read 2027-01-01, sprint S2 — รีวิว + Wish list (2027-01-18 → 2027-02-14)
Parent epic: SCRUM-10 Review
Also read: the team meeting of 2026-12-24 (GitHub issue #29), which decided that reading review text needs a sign-in while the average rating and the review count stay public. The table, its limits and the privacy rule come from SCRUM-30 (Sprint 1, `docs/erd.md` → reviews).

## Acceptance criteria (as written)
- AC1: ต้อง login ก่อนรีวิว ได้ 1 รีวิวต่อวิชา แก้ไข/ลบของตัวเองได้
- AC2: กรองคำหยาบไทย + อังกฤษ
- AC3: รายงานรีวิวได้ admin ซ่อนรีวิวได้
- AC4: หน้าวิชาแสดงรีวิวทั้งหมด + คะแนนเฉลี่ย
- AC5: Seed รีวิวชุดแรกจาก focus group

## Subtasks (as written)
- REV-01 (SCRUM-101) · Review form: text area + star rating (also edit / delete own review) — UI
- REV-02 (SCRUM-102) · Review list on course detail: all reviews + average rating — UI
- REV-03 (SCRUM-103) · POST review — API
- REV-04 (SCRUM-104) · GET reviews by course id — API. Note: shared with the instructor feedback page (FB-04); the instructor side never gets student data
- REV-05 (SCRUM-105) · PUT / DELETE my review — API
- REV-06 (SCRUM-106) · Require SSO login before posting — Backend
- REV-07 (SCRUM-107) · Profanity filter (Thai + English) — Backend. Note: needs a Thai word list
- REV-09 (SCRUM-109) · One review per student per course; edit / delete own review logic — Backend
- REV-11 (SCRUM-111) · Insert review — Database
- REV-12 (SCRUM-112) · Select reviews by course id (+ average rating) — Database
- REV-13 (SCRUM-113) · Review moderation: report button + admin can hide a review — Backend. Note: staff worry that negative reviews hurt instructors
- REV-14 (SCRUM-114) · Seed reviews from focus group (admin / CSV import, marked as focus-group) — Backend. Note: the registrar does not send student lists, so a focus group of real students writes the first reviews

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | WHEN a signed-in student submits a rating and a review text for a course, THE SYSTEM SHALL store the review and show it on that course's page. | AC1, REV-01, REV-03, REV-11 |
| R2 | IF a caller who is not signed in submits, edits or deletes a review, THEN THE SYSTEM SHALL respond `401` and store nothing. | AC1, REV-06 |
| R3 | IF a signed-in user who is not a student submits a review, THEN THE SYSTEM SHALL respond `403` and store nothing. `[pending Q1]` | AC1, REV-06 |
| R4 | WHEN a student submits a review for a course they have already reviewed, THE SYSTEM SHALL replace the rating and text of their earlier review, so the course keeps one review from that student. | AC1, REV-09, SCRUM-30 Q2 |
| R5 | WHEN a student edits their own review, THE SYSTEM SHALL store the new rating and text and show when it was last edited. | AC1, REV-01, REV-05, REV-09 |
| R6 | WHEN a student deletes their own review, THE SYSTEM SHALL remove it from the course page, the average rating and the review count. | AC1, REV-01, REV-05, REV-09 |
| R7 | IF a student tries to edit or delete a review that someone else wrote, THEN THE SYSTEM SHALL refuse and leave the review unchanged. | AC1, REV-09 |
| R8 | IF the rating is not a whole number from 1 to 5, THEN THE SYSTEM SHALL respond `400` naming `rating` and store nothing. | REV-03, SCRUM-30 Q1 |
| R9 | IF the review text is longer than 2,000 characters, or shorter than the agreed minimum, THEN THE SYSTEM SHALL respond `400` naming the text field and store nothing. `[pending Q2]` | REV-03, SCRUM-30 Q3 |
| R10 | IF a new or edited review text contains a word from the Thai or English profanity list, THEN THE SYSTEM SHALL handle it as agreed and never show the word on the course page. `[pending Q3, Q4]` | AC2, REV-07 |
| R11 | WHILE a user is signed in, WHEN they open a course page, THE SYSTEM SHALL show the visible reviews of that course with rating, text and date, newest first, and never the author's name, student ID or any other identity. `[pending Q5]` | AC4, REV-02, REV-04, REV-12, issue #29 |
| R12 | WHILE a visitor is not signed in, THE SYSTEM SHALL show the average rating and the review count of a course but not the review texts, and invite them to sign in to read them. | AC4, issue #29 |
| R13 | THE SYSTEM SHALL compute the average rating and the review count on course cards and the course page from the visible reviews only. | AC4, REV-12 |
| R14 | WHILE a course has no visible review, THE SYSTEM SHALL return no average rating, and the UI SHALL show "ยังไม่มีรีวิว", never 0. | AC4, SCRUM-14 design §3 |
| R15 | WHILE a student is signed in, THE SYSTEM SHALL mark which review on a course page is their own, so they can edit or delete it, without telling anyone else who wrote it. | AC1, REV-01 |
| R16 | WHEN a signed-in user reports a review, THE SYSTEM SHALL record the report once per user and review, and never show who reported it. `[pending Q6]` | AC3, REV-13 |
| R17 | WHEN an admin hides a review, THE SYSTEM SHALL remove it from every course page, average rating and review count until an admin shows it again. `[pending Q7]` | AC3, REV-13 |
| R18 | THE SYSTEM SHALL give admins a list of the reported reviews, most reported first, with the course, the text and the number of reports. `[pending Q8]` | AC3, REV-13 |
| R19 | IF a user who is not an admin tries to hide, show or list reported reviews, THEN THE SYSTEM SHALL respond `401` or `403` before doing anything else. | AC3, REV-13, AGENTS.md (role checks first) |
| R20 | WHEN an admin imports a file of focus-group reviews, THE SYSTEM SHALL store each review marked as coming from the focus group and linked to no student account. `[pending Q9, Q10]` | AC5, REV-14 |
| R21 | IF any row of a focus-group file has an unknown course code, a rating outside 1 to 5 or a text over 2,000 characters, THEN THE SYSTEM SHALL import nothing and report the row number and the problem. | AC5, REV-14, SCRUM-19 design §3 (one transaction) |
| R22 | THE SYSTEM SHALL never return `student_id`, the author's name or the reporter's identity in any review response, to students, instructors or admins. | AC1, AC3, REV-04, SCRUM-30 R2 |

## Open questions
### Q1 Who may write a review
Gap: AC1 says "ต้อง login" but not which roles. Issue #29 proposed "students only", but the meeting did not decide it.
Options: (a) students only; instructors and admins get `403`; (b) every signed-in user; (c) students and admins (so admins can test).
Suggested default: (a), because a review is a student's experience of a course, and an instructor reviewing their own course would distort the average.
Blocks: R3.

### Q2 Is the review text required, and how short may it be
Gap: SCRUM-30 caps the text at 2,000 characters but sets no minimum. The story says "เขียนรีวิวและให้ดาว".
Options: (a) required, at least 1 character that is not a space; (b) optional: a rating alone is a review; (c) required, at least 10 characters.
Suggested default: (a), because a review without text tells other students nothing, and a higher minimum only invites filler.
Blocks: R9.

### Q3 What happens to a text with profanity
Gap: AC2 says "กรองคำหยาบ" but not whether to refuse, mask or hide.
Options: (a) refuse with `400` and ask the student to rewrite, without saying which word matched; (b) accept and replace each matched word with `***`; (c) accept and hide the review until an admin checks it.
Suggested default: (a), because the student fixes it at once, nothing offensive is stored, and admins get no extra work.
Blocks: R10.

### Q4 The Thai word list and how it matches
Gap: REV-07 needs a Thai word list, and Thai has no spaces between words, so a plain substring match flags innocent words (for example a rude short word inside a longer normal word).
Options: (a) a word list kept in the repository by the team, matched as substrings after `thai_text.normalize`, with an allow list of normal words that contain a listed word; (b) split the text into words with PyThaiNLP and match whole words (a new dependency, Ask first); (c) English list only in S2, Thai later.
Suggested default: (a), because it needs no new dependency, every match can be explained, and the allow list fixes false alarms as they appear. Who writes the first list (PO, a teammate, the focus group) also needs a name.
Blocks: R10.

### Q5 Order and paging of the reviews on a course page
Gap: AC4 says "แสดงรีวิวทั้งหมด" but not the order or whether a long list comes in pages.
Options: (a) newest first, pages of 20 with a "load more" button, like search paging; (b) newest first, all at once; (c) highest rating first.
Suggested default: (a), because "all reviews" stays true through "load more", and adding paging later would change the contract.
Blocks: R11.

### Q6 Who may report a review
Gap: AC3 says "รายงานรีวิวได้" but not by whom, or what a report contains.
Options: (a) any signed-in user, once per review, with no reason text; (b) any signed-in user with a reason picked from a short list (rude, false, off topic); (c) students only.
Suggested default: (a), because instructors are the people staff worry about (REV-13), so they must be able to report, and a reason list can come later.
Blocks: R16.

### Q7 What a hidden review means for its author
Gap: REV-13 lets an admin hide a review but does not say what the author sees, or what happens when they edit it.
Options: (a) the author still sees their review, marked "ซ่อนโดยผู้ดูแล", and editing it does not show it again; (b) the author no longer sees it and may write a new one; (c) hiding deletes the review.
Suggested default: (a), because the author learns why it is gone, the one-review rule still holds, and an admin's decision is not undone by an edit.
Blocks: R17.

### Q8 Where the admin works in S2
Gap: Sprint 1 has no admin page (SCRUM-14 Q4), and AC3 does not say whether the admin needs one now.
Options: (a) a small admin page listing reported reviews with hide and show buttons; (b) admin endpoints only, called by hand; (c) hide and show buttons on the course page, visible to admins only, plus the list as an endpoint.
Suggested default: (c), because an admin sees the review in place, the frontend adds two buttons instead of a new page, and the list still finds reports that nobody has looked at.
Blocks: R18.

### Q9 How focus-group reviews appear
Gap: AC5 seeds the first reviews from a focus group. Nothing says whether readers see that they came from it, or whether they count in the average.
Options: (a) shown with a small label "จาก focus group" and counted in the average and the count; (b) shown like any other review; (c) shown with the label, not counted in the average.
Suggested default: (a), because it is honest about where the text came from, and leaving it out of the average would leave most courses at "ยังไม่มีรีวิว" for the whole sprint.
Blocks: R20.

### Q10 How the focus-group file reaches the system
Gap: REV-14 says "admin / CSV import" but not the columns or who runs it.
Options: (a) a CSV file (`course_code`, `rating`, `review_text`) loaded by a command, like `python -m app.sync` for courses; (b) an upload page for admins; (c) both.
Suggested default: (a), because the course import already works this way, and an upload page needs the admin page of Q8.
Blocks: R20, R21.

### Q11 May a student review a course outside their programme
Gap: ADR 0005 hides courses that are not open to a student's programme in search, but a student can still open such a course by its address. SCRUM-32 (S3) will check that the student passed the course.
Options: (a) yes, any course, until SCRUM-32 checks passed courses; (b) only the courses open to their programme.
Suggested default: (a), because a student may have taken the course under an older rule, and SCRUM-32 is the real check.
Blocks: none; it decides one `403` case.

## Dependencies
- SCRUM-30 (S1, done): the `reviews` table, the 1 to 5 rating, the 2,000 character limit, one review per student and course, and `student_id` kept server-internal.
- SCRUM-16 (S1, done): sign-in, roles and the role guard. Mock accounts stand in for KMUTT SSO until SCRUM-18 (S3), so REV-06 means "signed in" in S2.
- SCRUM-19 (S1, done): the course page that shows the reviews, and the course import that the focus-group import copies.
- SCRUM-21 (S1, done): course cards already carry `average_rating` and `review_count`, set to `null` and 0 until this story fills them.
- Hiding and reporting need new columns or a new table: a schema change, Ask first, decided at Gate 2.
- SCRUM-17 (S2) waits for this story: the SSO request form is sent with a demo of search and review.
- SCRUM-32 (S3) adds the passed-course check. SCRUM-36 (S4) shows reviews to instructors through `/feedback/reviews`, anonymous only.

## Out of scope
- Only students who passed the course may review (SCRUM-32, S3).
- The instructor feedback page and `/feedback/reviews` (SCRUM-36, S4).
- Replies to reviews, likes or "helpful" votes.
- Real KMUTT SSO sign-in (SCRUM-18, S3).
- Notifying an author when their review is reported or hidden.
