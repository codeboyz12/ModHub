"""Shared fixtures. Tests that touch the database use DATABASE_URL (default: local dev database)."""

import os
import subprocess
import sys
import uuid
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
from sqlalchemy import Engine, create_engine, make_url, pool, text
from sqlalchemy.orm import Session

from app.main import create_app
from app.shared.config import get_settings
from app.shared.db import get_session

BACKEND_DIR = Path(__file__).resolve().parent.parent
CONTRACT = Path(__file__).resolve().parents[2] / "docs" / "api" / "openapi.yaml"
CONTRACT_URI = "urn:modhub:openapi"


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


@pytest.fixture(scope="session")
def contract() -> dict[str, Any]:
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def contract_schema(contract: dict[str, Any]) -> Callable[[str], Draft202012Validator]:
    """A validator for one schema of components.schemas, following its $refs."""
    registry = Registry().with_resource(
        CONTRACT_URI, Resource.from_contents(contract, default_specification=DRAFT202012)
    )

    def validator(name: str) -> Draft202012Validator:
        return Draft202012Validator(
            {"$ref": f"{CONTRACT_URI}#/components/schemas/{name}"}, registry=registry
        )

    return validator


@pytest.fixture(scope="session")
def problem_validator(
    contract_schema: Callable[[str], Draft202012Validator],
) -> Draft202012Validator:
    """Validates against components.schemas.Problem, following its $ref to InvalidParam."""
    return contract_schema("Problem")


@pytest.fixture
def api(app: FastAPI, client: TestClient, db_session: Session) -> Iterator[TestClient]:
    """The test client, reading through `db_session`: what a test adds is rolled back after it."""
    app.dependency_overrides[get_session] = lambda: db_session
    yield client


@pytest.fixture
def assert_problem(
    problem_validator: Draft202012Validator,
) -> Callable[[httpx.Response, int, str], dict[str, Any]]:
    """Assert the response is a problem document with this status and code; return its body."""

    def check(response: httpx.Response, status: int, code: str) -> dict[str, Any]:
        assert response.status_code == status
        assert response.headers["content-type"] == "application/problem+json"
        body = response.json()
        problem_validator.validate(body)
        assert body["status"] == status
        assert body["code"] == code
        assert body["type"] == "about:blank"
        assert body["instance"] == response.request.url.path
        return body

    return check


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
