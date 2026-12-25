"""Shared fixtures. Tests that touch the database use DATABASE_URL (default: local dev database)."""

import os
import subprocess
import sys
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, make_url, pool, text
from sqlalchemy.orm import Session

from app.main import create_app
from app.shared.config import get_settings

BACKEND_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture
def app() -> FastAPI:
    return create_app()


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@contextmanager
def new_database() -> Iterator[str]:
    """A new, empty database on the server in DATABASE_URL, dropped afterwards."""
    server_url = make_url(get_settings().database_url)
    name = f"modhub_test_{uuid.uuid4().hex[:12]}"
    # CREATE DATABASE and DROP DATABASE cannot run inside a transaction.
    admin = create_engine(server_url, isolation_level="AUTOCOMMIT", poolclass=pool.NullPool)
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    try:
        yield server_url.set(database=name).render_as_string(hide_password=False)
    finally:
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        admin.dispose()


def run_backend_module(database_url: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Run `python <args>` from backend/ in a new process, against `database_url`.

    A new process, because the settings are read once per process.
    """
    result = subprocess.run(
        [sys.executable, *args],
        cwd=BACKEND_DIR,
        env={**os.environ, "DATABASE_URL": database_url},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return result


@pytest.fixture
def backend_module() -> Callable[..., subprocess.CompletedProcess[str]]:
    """`run_backend_module` for tests: `backend_module(url, "-m", "app.migrate")`."""
    return run_backend_module


@pytest.fixture
def empty_database_url() -> Iterator[str]:
    """A new, empty database for one test."""
    with new_database() as url:
        yield url


@pytest.fixture(scope="module")
def migrated_engine() -> Iterator[Engine]:
    """An engine on a new database with every migration applied, shared by one test module."""
    with new_database() as url:
        run_backend_module(url, "-m", "app.migrate")
        engine = create_engine(url, poolclass=pool.NullPool)
        try:
            yield engine
        finally:
            engine.dispose()


@pytest.fixture
def db_session(migrated_engine: Engine) -> Iterator[Session]:
    """A session on the migrated database. Everything the test writes is rolled back after it.

    A failed statement inside `db_session.begin_nested()` rolls back to that savepoint only, so
    a test can check that the database rejects a row and then keep going.
    """
    with migrated_engine.connect() as connection:
        transaction = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            transaction.rollback()
