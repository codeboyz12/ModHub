"""Add the test data: `uv run python -m app.seed`.

Run it after `app.migrate`. It adds only what is missing, so running it again changes nothing.
It prints counts only, never an external_id or a programme. It refuses to run in production.
"""

import sys

from sqlalchemy.orm import Session

from app.auth import seed_test_accounts
from app.shared.config import get_settings
from app.shared.db import get_engine


def main() -> None:
    # Checked before anything connects to the database.
    if get_settings().app_env == "production":
        sys.exit("Refused to seed: APP_ENV is production. Test data must never go there.")

    # One transaction: committed once at the end, or rolled back as a whole on an error.
    with Session(get_engine()) as session, session.begin():
        accounts = seed_test_accounts(session)

    print(f"Added {accounts} test account(s)")


if __name__ == "__main__":
    main()
