"""Business logic of courses: the course detail and the department list."""

from sqlalchemy.orm import Session

from app.courses import repository
from app.courses.schemas import CourseDetail, DepartmentList, SectionOut
from app.shared.errors import NotFoundError


class CourseNotFoundError(NotFoundError):
    """No course has the id. Its own code lets the UI tell it from a wrong URL (`not_found`)."""

    code = "course_not_found"


def get_course_detail(session: Session, course_id: int) -> CourseDetail:
    course = repository.get_course(session, course_id)
    if course is None:
        raise CourseNotFoundError("No course has this course_id.")
    sections = [
        SectionOut(
            section_id=section.section_id,
            section_no=section.section_no,
            instructor_name=instructor_name,
            day_of_week=section.day_of_week,
            start_time=section.start_time,
            end_time=section.end_time,
        )
        for section, instructor_name in repository.list_sections(session, course_id)
    ]
    return CourseDetail(
        course_id=course.course_id,
        code=course.code,
        name_th=course.name_th,
        name_en=course.name_en,
        department=course.department,
        credits=course.credits,
        # No review can be written in Sprint 1, so there is no rating yet (SCRUM-19 design §3).
        # SCRUM-31 fills these from the reviews table.
        average_rating=None,
        review_count=0,
        sections=sections,
        detail=course.detail,
    )


def list_departments(session: Session) -> DepartmentList:
    """Every department with at least one course, so each filter choice gives results.

    Not filtered by the student's programme: the pilot has one department (SCRUM-21 design §9).
    """
    return DepartmentList(items=repository.list_departments(session))
