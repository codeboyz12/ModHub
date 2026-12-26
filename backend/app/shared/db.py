"""Database engine, sessions and the model base. Features get a session through `get_session`."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session

from app.shared.config import get_settings


class Base(DeclarativeBase):
    """Base class of every ORM model. The tables themselves are created by Alembic migrations."""


@lru_cache
def get_engine() -> Engine:
    """One engine per process, created on first use so tests can set the environment first."""
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        # Errors reach the log, and a parameter may be an external_id: leave the values out.
        hide_parameters=True,
        # Fail fast when the database is unreachable, so /health answers 503 quickly.
        connect_args={"connect_timeout": 3},
    )


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one session per request, closed when the request ends."""
    with Session(get_engine()) as session:
        yield session
