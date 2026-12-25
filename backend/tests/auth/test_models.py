"""The users and auth_sessions tables of migration 0002 (SCRUM-16 R1, R15; design §4)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import AuthSession, User


def make_user(external_id: str, role: str = "student", programme: str | None = None) -> User:
    return User(external_id=external_id, name="บัญชีทดสอบ", role=role, programme=programme)


def test_role_is_checked(db_session: Session) -> None:
    # R1: role is one of student, instructor and admin.
    for role in ("student", "instructor", "admin"):
        db_session.add(make_user(f"{role}-account", role=role))
    db_session.flush()

    with pytest.raises(IntegrityError, match="users_role_check"):
        with db_session.begin_nested():
            db_session.add(make_user("teacher-account", role="teacher"))


def test_external_id_is_unique(db_session: Session) -> None:
    # R1: one row per login account.
    db_session.add(make_user("same-account"))
    db_session.flush()

    with pytest.raises(IntegrityError, match="users_external_id_key"):
        with db_session.begin_nested():
            db_session.add(make_user("same-account", role="instructor"))


def test_programme_may_be_null(db_session: Session) -> None:
    # R15: the programme is stored when it is known, and may be missing.
    known = make_user("student-with-programme", programme="MTH")
    unknown = make_user("student-without-programme")
    instructor = make_user("instructor-account", role="instructor")
    db_session.add_all([known, unknown, instructor])
    db_session.flush()

    db_session.expire_all()
    assert known.programme == "MTH"
    assert unknown.programme is None
    assert instructor.programme is None


def test_new_user_gets_an_id_and_creation_time(db_session: Session) -> None:
    user = make_user("new-account")
    db_session.add(user)
    db_session.flush()
    db_session.refresh(user)

    assert isinstance(user.user_id, uuid.UUID)
    assert user.created_at.tzinfo is not None


def test_sessions_go_with_their_user(db_session: Session) -> None:
    # Deleting a user deletes their sessions (on delete cascade), so none is left behind.
    user = make_user("signed-in-account")
    db_session.add(user)
    db_session.flush()
    expires_at = datetime.now(UTC) + timedelta(hours=8)
    db_session.add_all(
        [
            AuthSession(token_hash="a" * 64, user_id=user.user_id, expires_at=expires_at),
            AuthSession(token_hash="b" * 64, user_id=user.user_id, expires_at=expires_at),
        ]
    )
    db_session.flush()

    db_session.execute(delete(User).where(User.user_id == user.user_id))

    remaining = db_session.scalar(select(func.count()).select_from(AuthSession))
    assert remaining == 0


def test_session_needs_an_existing_user(db_session: Session) -> None:
    expires_at = datetime.now(UTC) + timedelta(hours=8)
    with pytest.raises(IntegrityError, match="auth_sessions_user_id_fkey"):
        with db_session.begin_nested():
            db_session.add(
                AuthSession(token_hash="c" * 64, user_id=uuid.uuid4(), expires_at=expires_at)
            )
