"""Business logic of sign-in, sessions and test accounts.

A function that an endpoint calls directly commits once, at its end. A function that another
service function builds on does not commit; its docstring says so.
"""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from urllib.parse import quote

from sqlalchemy.orm import Session

from app.auth import repository
from app.auth.models import User
from app.shared.config import get_settings
from app.shared.errors import NotAuthenticatedError

# Counted from sign-in and never renewed (SCRUM-16 Q2).
SESSION_LIFETIME = timedelta(hours=8)

# Invented people (SCRUM-16 design §4). The names match frontend/src/features/auth/handlers.ts.
# The two students have different programmes, so the programme filter can be shown.
TEST_ACCOUNTS = [
    {
        "external_id": "student1",
        "name": "สมชาย ทดสอบ",
        "role": "student",
        "programme": "MTH",
    },
    {
        "external_id": "student2",
        "name": "สุดา ตัวอย่าง",
        "role": "student",
        "programme": "CS",
    },
    {
        "external_id": "instructor1",
        "name": "อ.วิภา ทดสอบ",
        "role": "instructor",
        "programme": None,
    },
    {
        "external_id": "admin1",
        "name": "ผู้ดูแล ทดสอบ",
        "role": "admin",
        "programme": None,
    },
]


# Invented people for the demo courses (SCRUM-19 design §4). They are not test accounts: the mock
# sign-in reads TEST_ACCOUNTS only, so it never lists them and refuses them. The first six
# instructors have the names of frontend/src/mocks/courses.ts.
_DEMO_INSTRUCTORS = {
    "instructor2": "อ.สมชาย ตัวอย่าง",
    "instructor3": "อ.สมหญิง สมมติ",
    "instructor4": "อ.วิชัย สมมติ",
    "instructor5": "อ.สุภา ตัวอย่าง",
    "instructor6": "อ.กิตติ ทดสอบ",
    "instructor7": "อ.นภา สมมติ",
    "instructor8": "อ.ปรีชา ตัวอย่าง",
    "instructor9": "อ.อรทัย สมมติ",
    "instructor10": "อ.ธนา ทดสอบ",
}
# external_id: (name, programme)
_DEMO_STUDENTS = {
    "student3": ("มานี ทดสอบ", "MTH"),
    "student4": ("ปิติ ตัวอย่าง", "CS"),
    "student5": ("ชูใจ สมมติ", "MTH"),
    "student6": ("วีระ ทดสอบ", "CS"),
    "student7": ("ดวงใจ ตัวอย่าง", "MTH"),
    "student8": ("สมคิด สมมติ", "CS"),
    "student9": ("จันทร์ ทดสอบ", "MTH"),
    "student10": ("เพชร ตัวอย่าง", "CS"),
}
DEMO_PEOPLE = [
    {"external_id": external_id, "name": name, "role": "instructor", "programme": None}
    for external_id, name in _DEMO_INSTRUCTORS.items()
] + [
    {"external_id": external_id, "name": name, "role": "student", "programme": programme}
    for external_id, (name, programme) in _DEMO_STUDENTS.items()
]


def seed_test_accounts(session: Session) -> int:
    """Add the missing test accounts and return how many were added. The caller commits."""
    return repository.insert_new_users(session, TEST_ACCOUNTS)


def seed_demo_people(session: Session) -> int:
    """Add the missing demo people and return how many were added. The caller commits."""
    return repository.insert_new_users(session, DEMO_PEOPLE)


def get_instructor_ids(session: Session) -> dict[str, uuid.UUID]:
    """The user_id of every instructor by external_id. Never log or print the keys.

    Users of any other role are left out, so the course import refuses them (SCRUM-19 T4).
    """
    users = repository.list_users_by_role(session, "instructor")
    return {user.external_id: user.user_id for user in users}


class UnknownAccountError(NotAuthenticatedError):
    """The account_id is not a test account. Its own code tells it from a missing session."""

    code = "unknown_account"


def get_login_url(redirect_to: str) -> str:
    """Where the browser goes to sign in. `redirect_to` is a path on this site, checked before."""
    settings = get_settings()
    if settings.auth_provider == "sso":
        # SCRUM-18 carries `redirect_to` through the SSO sign-in.
        return settings.sso_login_url
    return f"/login/mock?redirect_to={quote(redirect_to, safe='')}"


def list_test_accounts(session: Session) -> list[User]:
    """The test accounts that are seeded, in the order of TEST_ACCOUNTS. Never another user."""
    order = [account["external_id"] for account in TEST_ACCOUNTS]
    users = repository.find_users_by_external_ids(session, order)
    return sorted(users, key=lambda user: order.index(user.external_id))


def sign_in_test_account(session: Session, account_id: str) -> tuple[User, str]:
    """Start a session for a test account and return the user and the cookie value.

    Any other user in the database is refused like an unknown one. Never log `account_id`.
    """
    for user in list_test_accounts(session):
        if user.external_id == account_id:
            token = create_session(session, user.user_id)
            session.commit()
            return user, token
    raise UnknownAccountError("This is not a test account.")


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(session: Session, user_id: uuid.UUID) -> str:
    """Start a session and return the cookie value. The caller commits.

    Only the hash is stored, so the returned value cannot be read again. Never log it.
    """
    now = datetime.now(UTC)
    repository.delete_expired_sessions(session, user_id, now)
    token = secrets.token_urlsafe(32)
    repository.insert_session(session, _hash_token(token), user_id, now + SESSION_LIFETIME)
    return token


def get_session_user(session: Session, token: str) -> User | None:
    """The user of this session, or None when it is unknown, expired or ended."""
    return repository.find_session_user(session, _hash_token(token), datetime.now(UTC))


def end_session(session: Session, token: str) -> None:
    """Delete the session, so its cookie stops working. Does nothing when it is unknown."""
    repository.delete_session(session, _hash_token(token))
    session.commit()
