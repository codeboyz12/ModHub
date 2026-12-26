"""GET /api/courses/departments: the choices of the department filter (SCRUM-21 R3)."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.courses.models import Course


def add_course(db_session: Session, code: str, department: str) -> None:
    db_session.add(Course(code=code, name_th="วิชาทดสอบ", department=department, credits=3))
    db_session.flush()


def test_lists_each_department_once_in_alphabetical_order(
    api: TestClient, db_session: Session, contract_schema
) -> None:
    # Added out of order, and MTH has two courses.
    add_course(db_session, "MTH231", "MTH")
    add_course(db_session, "CSS101", "CSS")
    add_course(db_session, "MTH232", "MTH")
    add_course(db_session, "PHY101", "PHY")

    response = api.get("/api/courses/departments")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    body = response.json()
    contract_schema("DepartmentList").validate(body)
    assert body == {"items": ["CSS", "MTH", "PHY"]}


def test_no_courses_gives_an_empty_list(api: TestClient, contract_schema) -> None:
    response = api.get("/api/courses/departments")

    assert response.status_code == 200
    body = response.json()
    contract_schema("DepartmentList").validate(body)
    assert body == {"items": []}


def test_is_not_read_as_a_course_id(api: TestClient, db_session: Session) -> None:
    # /courses/{course_id} would answer 400 for "departments", as it is not a number.
    add_course(db_session, "MTH231", "MTH")

    response = api.get("/api/courses/departments")

    assert response.status_code == 200
    assert response.json() == {"items": ["MTH"]}
