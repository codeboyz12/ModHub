# Tasks: SCRUM-30

[ ] T1  Create the reviews table   (Ask first: migration)
        Covers R1 R4 R5 R6 R7 R8   Role backend   Size S   Needs SCRUM-19/T1   Jira SCRUM-110
        Done when `tests/reviews/test_models.py` and `test_migrate.py::test_single_head` pass, and `docs/erd.md` marks `reviews` decided
[ ] T2  Add the public form of a review without the student id
        Covers R2 R3   Role backend   Size S   Needs T1   Jira SCRUM-110
        Done when `tests/reviews/test_public_review.py` and `tests/contract/test_privacy.py` pass

T1 is parallel with SCRUM-25/T1 (both add a migration: the second to merge rebases).
Acceptance tests for R1 to R8: tester, in tests/acceptance/SCRUM-30/
Branches: feat/SCRUM-30/T1, feat/SCRUM-30/T2
