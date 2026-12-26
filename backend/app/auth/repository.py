"""Database access for users and sessions."""

from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.models import User


def insert_new_users(session: Session, users: list[dict[str, Any]]) -> int:
    """Insert the users whose external_id is not stored yet. Returns how many were inserted."""
    statement = (
        insert(User)
        .values(users)
        .on_conflict_do_nothing(index_elements=[User.external_id])
        .returning(User.user_id)
    )
    return len(session.scalars(statement).all())
