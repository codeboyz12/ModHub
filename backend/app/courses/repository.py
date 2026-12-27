"""Database access for courses. SQL lives only in repositories."""

from collections import defaultdict
from collections.abc import Collection, Mapping
from typing import Any

from sqlalchemy import delete, func, insert, select
from sqlalchemy.orm import Session

from app.auth import User
from app.courses.models import Course, CourseProgramme, Section


def get_course(session: Session, course_id: int) -> Course | None:
    return session.get(Course, course_id)


def list_sections(session: Session, course_id: int) -> list[tuple[Section, str | None]]:
    """Every section of the course with its instructor's name (None when there is none).

    In weekly order: day, then start time, then section number.
    """
    statement = (
        select(Section, User.name)
        .outerjoin(User, User.user_id == Section.instructor_id)
        .where(Section.course_id == course_id)
        .order_by(Section.day_of_week, Section.start_time, Section.section_no)
    )
    return [(section, name) for section, name in session.execute(statement)]


def list_departments(session: Session) -> list[str]:
    """The distinct department codes of the courses, in alphabetical order."""
    statement = select(Course.department).distinct().order_by(Course.department)
    return list(session.scalars(statement))


# The course import. Each read takes all its keys at once, so the number of queries does not grow
# with the file. Nothing here commits.


def find_courses_by_codes(session: Session, codes: Collection[str]) -> list[Course]:
    return list(session.scalars(select(Course).where(Course.code.in_(codes))))


def find_sections_by_courses(session: Session, course_ids: Collection[int]) -> list[Section]:
    return list(session.scalars(select(Section).where(Section.course_id.in_(course_ids))))


def find_programmes_by_courses(
    session: Session, course_ids: Collection[int]
) -> defaultdict[int, set[str]]:
    """The programmes of each course; an empty set for a course open to every programme."""
    statement = select(CourseProgramme.course_id, CourseProgramme.programme).where(
        CourseProgramme.course_id.in_(course_ids)
    )
    programmes: defaultdict[int, set[str]] = defaultdict(set)
    for course_id, programme in session.execute(statement):
        programmes[course_id].add(programme)
    return programmes


def insert_courses(session: Session, courses: list[Course]) -> None:
    """Insert the courses and fill in their `course_id`."""
    session.add_all(courses)
    session.flush()


def insert_sections(session: Session, sections: list[Section]) -> None:
    session.add_all(sections)
    session.flush()


def update_courses(session: Session, changes: list[tuple[Course, dict[str, Any]]]) -> None:
    """Write the new values of each course and move its `updated_at`."""
    for course, values in changes:
        for column, value in values.items():
            setattr(course, column, value)
        # Set here because `onupdate` does not run when only the programmes changed.
        course.updated_at = func.now()
    session.flush()


def update_sections(session: Session, changes: list[tuple[Section, dict[str, Any]]]) -> None:
    for section, values in changes:
        for column, value in values.items():
            setattr(section, column, value)
    session.flush()


def replace_programmes(session: Session, programmes: Mapping[int, Collection[str]]) -> None:
    """Replace the whole programme list of each course_id. An empty list only deletes."""
    session.execute(delete(CourseProgramme).where(CourseProgramme.course_id.in_(programmes)))
    rows = [
        {"course_id": course_id, "programme": programme}
        for course_id, codes in programmes.items()
        for programme in codes
    ]
    if rows:
        session.execute(insert(CourseProgramme), rows)
