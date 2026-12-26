"""Course data for the search tests. Rows are added inside the rolled-back `db_session`."""

from collections.abc import Callable, Sequence
from datetime import time

import pytest
from sqlalchemy.orm import Session

from app.courses import Course, Section

# (day of the week, start, end) of one section, for example (1, "09:00", "12:00").
SectionTimes = tuple[int, str, str]


@pytest.fixture
def add_course(db_session: Session) -> Callable[..., Course]:
    """Add a course with one section per entry of `sections`; return the course."""

    def add(code: str, department: str = "MTH", sections: Sequence[SectionTimes] = ()) -> Course:
        course = Course(code=code, name_th=f"วิชา {code}", department=department, credits=3)
        db_session.add(course)
        db_session.flush()
        for number, (day, start, end) in enumerate(sections, start=1):
            db_session.add(
                Section(
                    course_id=course.course_id,
                    section_no=str(number),
                    day_of_week=day,
                    start_time=time.fromisoformat(start),
                    end_time=time.fromisoformat(end),
                )
            )
        db_session.flush()
        return course

    return add
