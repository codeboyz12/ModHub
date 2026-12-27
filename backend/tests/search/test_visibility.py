"""Who sees which courses in GET /api/courses/search (SCRUM-21 R14, R15, design §3).

A signed-in student with a programme sees the courses open to that programme or open to all,
and `total` counts only those. Everyone else sees every course: a student without a programme,
an instructor, an admin, a visitor, and an expired or unknown session (never a 401). Programme
codes and names are invented.
"""

import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.auth import User
from app.auth.models import AuthSession
from app.auth.service import create_session
from app.courses import CourseProgramme

SEARCH = "/api/courses/search"
MON = 1
EVERY_COURSE = (["MTH100", "MTH200", "MTH300", "MTH400"], 4)


@pytest.fixture
def courses(db_session: Session, add_course) -> None:
    """MTH100 is open to all, MTH200 to MTH only, MTH300 to CS only, MTH400 to MTH and CS."""
    add_course("MTH100", sections=[(MON, "09:00", "12:00")])
    for code, programmes in (("MTH200", ["MTH"]), ("MTH300", ["CS"]), ("MTH400", ["MTH", "CS"])):
        course = add_course(code, sections=[(MON, "09:00", "12:00")])
        db_session.add_all(
            CourseProgramme(course_id=course.course_id, programme=programme)
            for programme in programmes
        )
    db_session.flush()


def sign_in(db_session: Session, role: str, programme: str | None = None) -> str:
    """Add a user and start a session for them; return the cookie value."""
    user = User(
        external_id=f"test-{role}-{programme}", name="ทดสอบ ระบบ", role=role, programme=programme
    )
    db_session.add(user)
    db_session.flush()
    return create_session(db_session, user.user_id)


def cookie(token: str) -> dict[str, str]:
    return {"Cookie": f"modhub_session={token}"}


def visible(api, headers: dict[str, str] | None = None, **params) -> tuple[list[str], int]:
    """The codes on the page and the total, for a caller with these headers."""
    response = api.get(SEARCH, params=params, headers=headers or {})
    assert response.status_code == 200
    body = response.json()
    return [card["code"] for card in body["items"]], body["total"]


# R14: a student with a programme


@pytest.mark.parametrize(
    ("programme", "expected"),
    [
        ("MTH", (["MTH100", "MTH200", "MTH400"], 3)),
        ("CS", (["MTH100", "MTH300", "MTH400"], 3)),
        ("PHY", (["MTH100"], 1)),  # a programme no course lists sees only the open ones
    ],
)
def test_student_with_a_programme_sees_courses_open_to_it_or_to_all(
    api, db_session, courses, programme, expected
) -> None:
    token = sign_in(db_session, "student", programme)

    assert visible(api, cookie(token)) == expected


def test_total_counts_only_the_visible_courses_on_every_page(api, db_session, courses) -> None:
    token = sign_in(db_session, "student", "MTH")

    assert visible(api, cookie(token), limit=1) == (["MTH100"], 3)
    assert visible(api, cookie(token), limit=1, offset=2) == (["MTH400"], 3)


def test_a_hidden_course_stays_hidden_with_a_keyword_and_filters(api, db_session, courses) -> None:
    token = sign_in(db_session, "student", "MTH")

    # MTH300 is open to CS only: searching for its code does not show it to an MTH student.
    assert visible(api, cookie(token), q="MTH300", day=MON) == ([], 0)
    assert visible(api, cookie(token), q="MTH400", day=MON) == (["MTH400"], 1)


def test_the_programme_is_never_in_the_response(api, db_session, courses) -> None:
    token = sign_in(db_session, "student", "MTH")

    response = api.get(SEARCH, headers=cookie(token))

    assert "programme" not in response.text
    assert "MTH400" in response.text


# R15: everyone else sees every course


@pytest.mark.parametrize(
    ("role", "programme"),
    [
        pytest.param("student", None, id="student-without-programme"),
        pytest.param("instructor", None, id="instructor"),
        pytest.param("admin", None, id="admin"),
        # Only students are limited, even if another role has a programme stored.
        pytest.param("instructor", "MTH", id="instructor-with-programme"),
    ],
)
def test_other_signed_in_users_see_every_course(api, db_session, courses, role, programme) -> None:
    token = sign_in(db_session, role, programme)

    assert visible(api, cookie(token)) == EVERY_COURSE


def test_visitor_sees_every_course(api, courses) -> None:
    assert visible(api) == EVERY_COURSE


def test_expired_session_counts_as_a_visitor(api, db_session, courses) -> None:
    token = sign_in(db_session, "student", "MTH")
    db_session.execute(
        update(AuthSession)
        .where(AuthSession.token_hash == hashlib.sha256(token.encode()).hexdigest())
        .values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
    )
    db_session.flush()

    assert visible(api, cookie(token)) == EVERY_COURSE


def test_unknown_session_counts_as_a_visitor(api, courses) -> None:
    assert visible(api, cookie("unknown-token")) == EVERY_COURSE
