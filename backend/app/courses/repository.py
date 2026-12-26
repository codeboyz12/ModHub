"""Database access for courses. SQL lives only in repositories."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import User
from app.courses.models import Course, Section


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
    return [(section, name) for section, name in session.execute(statement).tuples()]


def list_departments(session: Session) -> list[str]:
    """The distinct department codes of the courses, in alphabetical order."""
    statement = select(Course.department).distinct().order_by(Course.department)
    return list(session.scalars(statement))
