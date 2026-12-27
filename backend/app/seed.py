"""Add the test data: `uv run python -m app.seed`.

Run it after `app.migrate`. It adds the test accounts, the demo people and the demo courses of
`seed/courses_mth.csv`. Running it again changes nothing, except that a course or section of that
file that was edited in the database gets the values of the file back (SCRUM-19 design §4).
It prints counts only, never an external_id or a programme. It refuses to run in production.
"""

import sys
from pathlib import Path

from sqlalchemy.orm import Session

from app.auth import seed_demo_people, seed_test_accounts
from app.shared.config import get_settings
from app.shared.db import get_engine
from app.sync import import_csv

COURSES_FILE = Path(__file__).resolve().parents[1] / "seed" / "courses_mth.csv"


def main() -> None:
    # Checked before anything connects to the database.
    if get_settings().app_env == "production":
        sys.exit("Refused to seed: APP_ENV is production. Test data must never go there.")

    # One transaction: committed once at the end, or rolled back as a whole on an error.
    with Session(get_engine()) as session, session.begin():
        accounts = seed_test_accounts(session)
        # Before the courses: the file names its instructors by external_id.
        people = seed_demo_people(session)
        counts = import_csv(session, COURSES_FILE)

    print(f"Added {accounts} test account(s)")
    print(f"Added {people} demo user(s)")
    for name, count in (("Courses", counts.courses), ("Sections", counts.sections)):
        print(
            f"{name}: {count.inserted} inserted, {count.updated} updated, {count.skipped} skipped"
        )


if __name__ == "__main__":
    main()
