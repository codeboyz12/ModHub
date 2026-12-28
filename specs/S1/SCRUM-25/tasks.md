# Tasks: SCRUM-25

[ ] T1  Create the wishlists table   (Ask first: migration)
        Covers R1 R2 R3 R4 R5 R6   Role backend   Size S   Needs SCRUM-19/T1   Jira SCRUM-84
        Done when `tests/wishlist/test_models.py` and `test_migrate.py::test_single_head` pass, and `docs/erd.md` marks `wishlists` decided

Parallel with SCRUM-30/T1 (both add a migration: the second to merge rebases).
Acceptance tests for R1 to R6: tester, in tests/acceptance/SCRUM-25/
Branch: feat/SCRUM-25/T1
