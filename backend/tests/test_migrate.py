"""Migrations and the migrate command (SCRUM-14 R5)."""

import subprocess
from collections.abc import Callable

from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, pool, text

from app.migrate import alembic_config

BackendModule = Callable[..., subprocess.CompletedProcess[str]]


def run_migrate(backend_module: BackendModule, database_url: str) -> list[str]:
    """Run the documented command in a new process and return its stdout lines."""
    return backend_module(database_url, "-m", "app.migrate").stdout.splitlines()


def installed_extensions(database_url: str) -> set[str]:
    engine = create_engine(database_url, poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            return set(connection.execute(text("SELECT extname FROM pg_extension")).scalars())
    finally:
        engine.dispose()


def table_names(database_url: str) -> set[str]:
    engine = create_engine(database_url, poolclass=pool.NullPool)
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def test_reports_applied_count(backend_module: BackendModule, empty_database_url: str) -> None:
    # Count the migrations in migrations/versions, so a story that adds one keeps this test green.
    script = ScriptDirectory.from_config(alembic_config())
    total = len(list(script.walk_revisions()))
    head = script.get_current_head()
    assert total >= 1

    assert run_migrate(backend_module, empty_database_url) == [
        f"Applied {total} migration(s), now at {head}"
    ]
    assert {"vector", "pg_trgm"} <= installed_extensions(empty_database_url)

    # A second run finds nothing left to apply.
    assert run_migrate(backend_module, empty_database_url) == [
        f"Applied 0 migration(s), now at {head}"
    ]


AUTH_TABLES = {"users", "auth_sessions"}
COURSE_TABLES = {"courses", "sections", "course_programmes"}
WISHLIST_TABLES = {"wishlists"}
REVIEW_TABLES = {"reviews"}


def test_downgrade_to_the_baseline_and_back(
    backend_module: BackendModule, empty_database_url: str
) -> None:
    # Every downgrade must work, so a bad migration can be rolled back.
    tables = AUTH_TABLES | COURSE_TABLES | WISHLIST_TABLES | REVIEW_TABLES
    run_migrate(backend_module, empty_database_url)
    assert tables <= table_names(empty_database_url)

    backend_module(empty_database_url, "-m", "alembic", "downgrade", "0001")
    assert not tables & table_names(empty_database_url)

    run_migrate(backend_module, empty_database_url)
    assert tables <= table_names(empty_database_url)


def test_downgrade_of_0003_keeps_the_users(
    backend_module: BackendModule, empty_database_url: str
) -> None:
    # Undoing the course tables (SCRUM-19 T1) leaves the tables of 0002 in place.
    run_migrate(backend_module, empty_database_url)
    assert COURSE_TABLES <= table_names(empty_database_url)

    backend_module(empty_database_url, "-m", "alembic", "downgrade", "0002")
    tables = table_names(empty_database_url)
    assert AUTH_TABLES <= tables
    assert not COURSE_TABLES & tables


def test_downgrade_of_0004_keeps_the_courses(
    backend_module: BackendModule, empty_database_url: str
) -> None:
    # Undoing the wishlists table (SCRUM-25 T1) leaves the users and the courses in place.
    run_migrate(backend_module, empty_database_url)
    assert WISHLIST_TABLES <= table_names(empty_database_url)

    backend_module(empty_database_url, "-m", "alembic", "downgrade", "0003")
    tables = table_names(empty_database_url)
    assert AUTH_TABLES | COURSE_TABLES <= tables
    assert not WISHLIST_TABLES & tables


def test_downgrade_of_0005_keeps_the_wishlists(
    backend_module: BackendModule, empty_database_url: str
) -> None:
    # Undoing the reviews table (SCRUM-30 T1) leaves every earlier table in place.
    run_migrate(backend_module, empty_database_url)
    assert REVIEW_TABLES <= table_names(empty_database_url)

    backend_module(empty_database_url, "-m", "alembic", "downgrade", "0004")
    tables = table_names(empty_database_url)
    assert AUTH_TABLES | COURSE_TABLES | WISHLIST_TABLES <= tables
    assert not REVIEW_TABLES & tables


SEARCH_INDEXES = {
    "ix_courses_department",
    "ix_sections_day_of_week_start_time",
    "ix_sections_instructor_id",
    "ix_courses_code_trgm",
    "ix_courses_name_th_trgm",
    "ix_courses_name_en_trgm",
    "ix_users_name_trgm",
}


def index_names(database_url: str) -> set[str]:
    engine = create_engine(database_url, poolclass=pool.NullPool)
    try:
        inspector = inspect(engine)
        return {
            index["name"]
            for table in ("courses", "sections", "users")
            for index in inspector.get_indexes(table)
        }
    finally:
        engine.dispose()


def test_downgrade_of_0006_keeps_the_tables(
    backend_module: BackendModule, empty_database_url: str
) -> None:
    # Undoing the search indexes (SCRUM-21 T6) drops only the indexes.
    run_migrate(backend_module, empty_database_url)
    assert SEARCH_INDEXES <= index_names(empty_database_url)

    backend_module(empty_database_url, "-m", "alembic", "downgrade", "0005")
    assert AUTH_TABLES | COURSE_TABLES | WISHLIST_TABLES | REVIEW_TABLES <= table_names(
        empty_database_url
    )
    assert not SEARCH_INDEXES & index_names(empty_database_url)


def test_single_head() -> None:
    # Two migrations written in parallel on the same parent give two heads, and
    # `alembic upgrade head` refuses to run. The same happens when both took the same
    # number, such as 0002. Whoever merges second rebases theirs onto the current head
    # and gives it the next number.
    heads = ScriptDirectory.from_config(alembic_config()).get_heads()
    assert len(heads) == 1, f"expected one migration head, found {heads}"
