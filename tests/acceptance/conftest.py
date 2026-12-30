"""Shared fixtures of the acceptance tests.

The temporary database and the test client are those of the backend tests. Every test starts
from the demo data and leaves nothing behind.
"""

import pytest

from app.auth import seed_demo_people, seed_test_accounts
from app.seed import COURSES_FILE
from app.sync import import_csv
from tests.conftest import api, app, auth_client, client, db_session, migrated_engine

__all__ = ["api", "app", "auth_client", "client", "db_session", "migrated_engine"]


@pytest.fixture
def demo_data(db_session):
    """The database with the test accounts and the 30 demo courses, as after `app.seed`."""
    seed_test_accounts(db_session)
    seed_demo_people(db_session)
    import_csv(db_session, COURSES_FILE)
    return db_session
