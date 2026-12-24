"""Migrations and the migrate command (SCRUM-14 R5)."""

import os
import subprocess
import sys
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, make_url, pool, text

from app.migrate import alembic_config
from app.shared.config import get_settings

BACKEND_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture
def empty_database_url() -> Iterator[str]:
    """A new, empty database on the server in DATABASE_URL, dropped after the test."""
    server_url = make_url(get_settings().database_url)
    name = f"modhub_test_migrate_{uuid.uuid4().hex[:12]}"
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


def run_migrate(database_url: str) -> list[str]:
    """Run the documented command in a new process and return its stdout lines."""
    result = subprocess.run(
        [sys.executable, "-m", "app.migrate"],
        cwd=BACKEND_DIR,
        env={**os.environ, "DATABASE_URL": database_url},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


def installed_extensions(database_url: str) -> set[str]:
    engine = create_engine(database_url, poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            return set(connection.execute(text("SELECT extname FROM pg_extension")).scalars())
    finally:
        engine.dispose()


def test_reports_applied_count(empty_database_url: str) -> None:
    # Count the migrations in migrations/versions, so a story that adds one keeps this test green.
    script = ScriptDirectory.from_config(alembic_config())
    total = len(list(script.walk_revisions()))
    head = script.get_current_head()
    assert total >= 1

    assert run_migrate(empty_database_url) == [f"Applied {total} migration(s), now at {head}"]
    assert {"vector", "pg_trgm"} <= installed_extensions(empty_database_url)

    # A second run finds nothing left to apply.
    assert run_migrate(empty_database_url) == [f"Applied 0 migration(s), now at {head}"]


def test_single_head() -> None:
    # Two migrations written in parallel on the same parent give two heads, and
    # `alembic upgrade head` refuses to run. The same happens when both took the same
    # number, such as 0002. Whoever merges second rebases theirs onto the current head
    # and gives it the next number.
    heads = ScriptDirectory.from_config(alembic_config()).get_heads()
    assert len(heads) == 1, f"expected one migration head, found {heads}"
