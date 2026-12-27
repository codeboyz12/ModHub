"""Database access for users and sessions."""

import uuid
from collections.abc import Iterable
from datetime import datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import AuthSession, User


def insert_new_users(session: Session, users: list[dict[str, Any]]) -> int:
    """Insert the users whose external_id is not stored yet. Returns how many were inserted."""
    statement = (
        insert(User)
        .values(users)
        .on_conflict_do_nothing(index_elements=[User.external_id])
        .returning(User.user_id)
    )
    return len(session.scalars(statement).all())


def find_users_by_external_ids(session: Session, external_ids: Iterable[str]) -> list[User]:
    """The stored users with these external_ids, in no fixed order."""
    return list(session.scalars(select(User).where(User.external_id.in_(external_ids))))


def list_users_by_role(session: Session, role: str) -> list[User]:
    """Every stored user with this role, in no fixed order."""
    return list(session.scalars(select(User).where(User.role == role)))


def insert_session(
    session: Session, token_hash: str, user_id: uuid.UUID, expires_at: datetime
) -> None:
    try:
        session.execute(
            insert(AuthSession).values(
                token_hash=token_hash, user_id=user_id, expires_at=expires_at
            )
        )
    except IntegrityError:
        # PostgreSQL puts the hash or the user id in the DETAIL line of its message, which
        # `hide_parameters` does not hide. `from None` keeps that message out of the logged trace.
        raise RuntimeError("The database rejected the new session.") from None


def delete_expired_sessions(session: Session, user_id: uuid.UUID, now: datetime) -> None:
    """Delete the expired sessions of this user only."""
    session.execute(
        delete(AuthSession).where(AuthSession.user_id == user_id, AuthSession.expires_at <= now)
    )


def find_session_user(session: Session, token_hash: str, now: datetime) -> User | None:
    """The user of a session that has not expired, read from the database."""
    return session.scalar(
        select(User)
        .join(AuthSession, AuthSession.user_id == User.user_id)
        .where(AuthSession.token_hash == token_hash, AuthSession.expires_at > now)
    )


def delete_session(session: Session, token_hash: str) -> None:
    session.execute(delete(AuthSession).where(AuthSession.token_hash == token_hash))
