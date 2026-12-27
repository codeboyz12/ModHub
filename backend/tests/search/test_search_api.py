"""GET /api/courses/search (SCRUM-21 R1, R5, R8 to R12): the endpoint, its cards and its errors.

The matching rules have their own tests (test_filters.py, test_keyword.py); these check what
reaches the client. Every name here is invented.
"""

from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from sqlalchemy import Engine, event, select
from sqlalchemy.orm import Session

from app.courses import Section

SEARCH = "/api/courses/search"
MON, TUE, WED = 1, 2, 3


def section_ids(db_session: Session, course_id: int) -> list[int]:
    statement = select(Section.section_id).where(Section.course_id == course_id)
    return list(db_session.scalars(statement.order_by(Section.section_no)))


@contextmanager
def count_statements(engine: Engine) -> Iterator[list[str]]:
    """The SQL statements sent while the block runs."""
    statements: list[str] = []

    def record(_connection, _cursor, statement, *_args) -> None:
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", record)


# R1, R5: a page of course cards, as in the contract


def test_returns_cards_that_match_the_contract(
    api, db_session, add_course, add_instructor, contract_schema
) -> None:
    somchai = add_instructor("อ.สมชาย ใจดี")
    course = add_course(
        "MTH231",
        sections=[(MON, "09:00", "12:00")],
        name_th="พีชคณิตเชิงเส้น",
        name_en="Linear Algebra",
        instructor=somchai,
    )
    add_course("MTH232", sections=[(TUE, "09:00", "12:00")], name_th="สถิติ")

    response = api.get(SEARCH, params={"q": "พีชคณิต"})

    assert response.status_code == 200
    body = response.json()
    contract_schema("SearchResponse").validate(body)
    [section_id] = section_ids(db_session, course.course_id)
    assert body == {
        "items": [
            {
                "course_id": course.course_id,
                "code": "MTH231",
                "name_th": "พีชคณิตเชิงเส้น",
                "name_en": "Linear Algebra",
                "department": "MTH",
                "credits": 3,
                # No reviews in Sprint 1: the rating slot is empty (SCRUM-31 fills it).
                "average_rating": None,
                "review_count": 0,
                "sections": [
                    {
                        "section_id": section_id,
                        "section_no": "1",
                        "instructor_name": "อ.สมชาย ใจดี",
                        "day_of_week": MON,
                        "start_time": "09:00",
                        "end_time": "12:00",
                    }
                ],
            }
        ],
        "total": 1,
        "limit": 20,
        "offset": 0,
    }


def test_section_without_an_instructor_has_no_name(api, add_course) -> None:
    add_course("MTH231", sections=[(MON, "09:00", "12:00")])

    [card] = api.get(SEARCH).json()["items"]

    assert [section["instructor_name"] for section in card["sections"]] == [None]


def test_accepts_every_parameter_and_repeated_values(api, add_course) -> None:
    add_course("MTH231", sections=[(MON, "09:00", "12:00"), (WED, "13:00", "16:00")])
    add_course("MTH300", sections=[(WED, "09:00", "12:00")])  # wrong day
    add_course("CPE231", department="CPE", sections=[(MON, "13:00", "16:00")])  # wrong time

    response = api.get(
        SEARCH,
        params=[
            ("q", "231"),
            ("dept", "MTH"),
            ("dept", "CPE"),
            ("day", str(MON)),
            ("day", str(TUE)),
            ("time", "08:30-12:30"),
            ("mode", "keyword"),
            ("limit", "5"),
            ("offset", "0"),
        ],
    )

    assert response.status_code == 200
    body = response.json()
    assert [card["code"] for card in body["items"]] == ["MTH231"]
    # The card lists only the section that matches the day and the time.
    assert [section["day_of_week"] for section in body["items"][0]["sections"]] == [MON]
    assert (body["total"], body["limit"], body["offset"]) == (1, 5, 0)


def test_paging_reports_the_limit_offset_and_total(api, add_course) -> None:
    for code in ("MTH100", "MTH200", "MTH300"):
        add_course(code)

    body = api.get(SEARCH, params={"limit": 1, "offset": 1}).json()

    assert [card["code"] for card in body["items"]] == ["MTH200"]
    assert (body["total"], body["limit"], body["offset"]) == (3, 1, 1)


def test_no_match_is_an_empty_page_not_a_course_id_error(api, contract_schema) -> None:
    # Mounted before /courses/{course_id}, so "search" is never read as a course id (a 400).
    response = api.get(SEARCH)

    assert response.status_code == 200
    body = response.json()
    contract_schema("SearchResponse").validate(body)
    assert body == {"items": [], "total": 0, "limit": 20, "offset": 0}


def test_sections_and_instructors_of_a_page_come_in_one_query(
    api, migrated_engine, add_course, add_instructor
) -> None:
    add_course("MTH100", sections=[(MON, "09:00", "12:00")], instructor=add_instructor("ก ทดสอบ"))
    with count_statements(migrated_engine) as one_card:
        assert len(api.get(SEARCH).json()["items"]) == 1

    for number in range(2, 7):
        add_course(
            f"MTH{number}00",
            sections=[(MON, "09:00", "12:00"), (WED, "13:00", "16:00")],
            instructor=add_instructor(f"อาจารย์ {number}"),
        )
    with count_statements(migrated_engine) as six_cards:
        assert len(api.get(SEARCH).json()["items"]) == 6

    # The total, the courses, and the sections with their instructors' names: never one per card.
    assert len(one_card) == len(six_cards) == 3


# R8 to R11: a bad parameter is a 400 that names it


@pytest.mark.parametrize(
    ("name", "value"),
    [
        pytest.param("q", "ก" * 301, id="R8-q-too-long"),
        pytest.param("day", "8", id="R9-day"),
        pytest.param("time", "12:30-08:30", id="R10-time"),
        pytest.param("mode", "fuzzy", id="R11-mode"),
    ],
)
def test_bad_parameter_is_400_naming_it(api, assert_problem, name, value) -> None:
    body = assert_problem(api.get(SEARCH, params={name: value}), 400, "validation_error")

    assert [param["name"] for param in body["invalid_params"]] == [name]


# R12: semantic search is not built in Sprint 1


def test_semantic_mode_is_501(api, add_course, assert_problem) -> None:
    add_course("MTH231")

    response = api.get(SEARCH, params={"q": "พีชคณิต", "mode": "semantic"})

    body = assert_problem(response, 501, "not_implemented")
    assert "พีชคณิต" not in body["detail"]
