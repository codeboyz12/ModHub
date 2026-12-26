"""GET /api/courses/{course_id} and the course schemas (SCRUM-19 R3, R4, R5)."""

from datetime import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.auth import User
from app.courses import CourseCard, SectionOut
from app.courses.models import Course
from app.courses.models import Section as SectionRow

LARGEST_BIGINT = 2**63 - 1


def add_course(db_session: Session, code: str = "MTH231", **fields: object) -> Course:
    values: dict[str, object] = {
        "code": code,
        "name_th": "พีชคณิตเชิงเส้น",
        "department": "MTH",
        "credits": 3,
    }
    course = Course(**(values | fields))
    db_session.add(course)
    db_session.flush()
    return course


def add_section(
    db_session: Session,
    course: Course,
    section_no: str,
    day: int,
    start: time,
    end: time,
    instructor: User | None = None,
) -> SectionRow:
    section = SectionRow(
        course_id=course.course_id,
        section_no=section_no,
        day_of_week=day,
        start_time=start,
        end_time=end,
        instructor_id=instructor.user_id if instructor else None,
    )
    db_session.add(section)
    db_session.flush()
    return section


def add_instructor(db_session: Session) -> User:
    user = User(external_id="inst-somchai", name="อ.สมชาย ใจดี", role="instructor")
    db_session.add(user)
    db_session.flush()
    return user


# R4: the course with every section


def test_returns_every_section(api: TestClient, db_session: Session, contract_schema) -> None:
    instructor = add_instructor(db_session)
    course = add_course(
        db_session,
        name_en="Linear Algebra",
        detail="เวกเตอร์และเมทริกซ์\n\nปริภูมิเวกเตอร์",
    )
    # Added out of order: the answer lists them by day, then start time.
    late = add_section(db_session, course, "2", 3, time(13, 30), time(16, 30), instructor)
    early = add_section(db_session, course, "1", 1, time(9, 0), time(12, 0))
    other = add_course(db_session, "MTH232")
    add_section(db_session, other, "1", 1, time(9, 0), time(12, 0), instructor)

    response = api.get(f"/api/courses/{course.course_id}")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    body = response.json()
    contract_schema("CourseDetail").validate(body)
    assert body == {
        "course_id": course.course_id,
        "code": "MTH231",
        "name_th": "พีชคณิตเชิงเส้น",
        "name_en": "Linear Algebra",
        "department": "MTH",
        "credits": 3,
        "detail": "เวกเตอร์และเมทริกซ์\n\nปริภูมิเวกเตอร์",
        "average_rating": None,
        "review_count": 0,
        "sections": [
            {
                "section_id": early.section_id,
                "section_no": "1",
                "instructor_name": None,
                "day_of_week": 1,
                "start_time": "09:00",
                "end_time": "12:00",
            },
            {
                "section_id": late.section_id,
                "section_no": "2",
                "instructor_name": "อ.สมชาย ใจดี",
                "day_of_week": 3,
                "start_time": "13:30",
                "end_time": "16:30",
            },
        ],
    }


def test_course_without_sections_or_optional_fields(
    api: TestClient, db_session: Session, contract_schema
) -> None:
    course = add_course(db_session, credits=0)

    body = api.get(f"/api/courses/{course.course_id}").json()

    contract_schema("CourseDetail").validate(body)
    assert (body["name_en"], body["detail"], body["credits"]) == (None, None, 0)
    assert body["sections"] == []


def test_instructor_is_named_never_identified(api: TestClient, db_session: Session) -> None:
    # SCRUM-19 design §6: responses hold the instructor's name only, never a user id.
    instructor = add_instructor(db_session)
    course = add_course(db_session)
    add_section(db_session, course, "1", 2, time(9, 0), time(12, 0), instructor)

    response = api.get(f"/api/courses/{course.course_id}")

    assert response.json()["sections"][0]["instructor_name"] == "อ.สมชาย ใจดี"
    assert "instructor_id" not in response.text
    assert str(instructor.user_id) not in response.text
    assert "inst-somchai" not in response.text


# R5: unknown and invalid ids


@pytest.mark.parametrize("course_id", [1, LARGEST_BIGINT])
def test_unknown_course_is_404(api: TestClient, assert_problem, course_id: int) -> None:
    body = assert_problem(api.get(f"/api/courses/{course_id}"), 404, "course_not_found")

    assert str(course_id) not in body["detail"]


@pytest.mark.parametrize(
    ("course_id", "reason"),
    [
        ("abc", "must be an integer"),
        ("1.5", "must be an integer"),
        ("0", "must be at least 1"),
        ("-1", "must be at least 1"),
        (str(LARGEST_BIGINT + 1), f"must be at most {LARGEST_BIGINT}"),
    ],
)
def test_bad_id_is_400(api: TestClient, assert_problem, course_id: str, reason: str) -> None:
    body = assert_problem(api.get(f"/api/courses/{course_id}"), 400, "validation_error")

    assert body["invalid_params"] == [{"name": "course_id", "in": "path", "reason": reason}]


# R3: the card that search returns (SCRUM-21/T4) has the contract's fields


def test_course_card_matches_the_contract(contract, contract_schema) -> None:
    card = CourseCard(
        course_id=7,
        code="MTH231",
        name_th="พีชคณิตเชิงเส้น",
        name_en=None,
        department="MTH",
        credits=3,
        average_rating=None,
        review_count=0,
        sections=[
            SectionOut(
                section_id=1,
                section_no="1",
                instructor_name=None,
                day_of_week=7,
                start_time=time(8, 0),
                end_time=time(23, 59),
            )
        ],
    )

    dumped = card.model_dump(mode="json")

    contract_schema("CourseCard").validate(dumped)
    assert dumped["sections"][0]["start_time"] == "08:00"
    assert set(dumped) == set(contract["components"]["schemas"]["CourseCard"]["properties"])
