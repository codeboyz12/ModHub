"""Shared by the sign-in tests: a client of the real app that works on the test database."""

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.shared.db import get_session


@pytest.fixture
def auth_client(db_session: Session) -> Callable[[FastAPI], AbstractContextManager[TestClient]]:
    """`with auth_client(app) as client:`. The cookie is Secure, so the client talks https.

    Each request gets its own session, as in production: what a request does not commit is
    rolled back when it ends. Redirects are not followed.
    """
    connection = db_session.connection()

    def new_session() -> Iterator[Session]:
        with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
            yield session

    @contextmanager
    def open_client(app: FastAPI) -> Iterator[TestClient]:
        app.dependency_overrides[get_session] = new_session
        with TestClient(app, base_url="https://testserver", follow_redirects=False) as client:
            yield client
        app.dependency_overrides.clear()

    return open_client
