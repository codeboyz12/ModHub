"""Business logic of courses: the course detail, the department list and the import."""

from collections.abc import Sequence
from typing import Any

from sqlalchemy.orm import Session

from app.courses import repository
from app.courses.models import Course, Section
from app.courses.schemas import (
    Counts,
    CourseDetail,
    DepartmentList,
    ImportCounts,
    SectionImport,
    SectionOut,
)
from app.shared.errors import NotFoundError

# What an import compares and writes. `code` and `section_no` are the keys it matches on.
COURSE_COLUMNS = ("name_th", "name_en", "detail", "department", "credits")
SECTION_COLUMNS = ("instructor_id", "day_of_week", "start_time", "end_time")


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


def upsert_courses(session: Session, rows: Sequence[SectionImport]) -> ImportCounts:
    """Insert or update the courses and sections of `rows`. The caller commits.

    What is already the same is not written, so its `updated_at` stays. Courses and sections that
    are not in `rows` stay as they are: an import never deletes them (SCRUM-19 design §4).
    """
    course_rows: dict[str, SectionImport] = {}
    for row in rows:
        course_rows.setdefault(row.code, row)

    # Everything stored is read before the first write.
    courses = {
        course.code: course for course in repository.find_courses_by_codes(session, course_rows)
    }
    stored_ids = [course.course_id for course in courses.values()]
    stored_programmes = repository.find_programmes_by_courses(session, stored_ids)
    stored_sections = {
        (section.course_id, section.section_no): section
        for section in repository.find_sections_by_courses(session, stored_ids)
    }

    new_courses: list[Course] = []
    course_changes: list[tuple[Course, dict[str, Any]]] = []
    programmes: dict[int, frozenset[str]] = {}
    for code, row in course_rows.items():
        values = {column: getattr(row, column) for column in COURSE_COLUMNS}
        course = courses.get(code)
        if course is None:
            new_courses.append(Course(code=code, **values))
            continue
        new_programmes = row.programmes != stored_programmes[course.course_id]
        if new_programmes:
            programmes[course.course_id] = row.programmes
        if new_programmes or _differs(course, values):
            course_changes.append((course, values))

    repository.insert_courses(session, new_courses)
    for course in new_courses:
        courses[course.code] = course
        programmes[course.course_id] = course_rows[course.code].programmes
    repository.update_courses(session, course_changes)
    repository.replace_programmes(session, programmes)

    new_sections: list[Section] = []
    section_changes: list[tuple[Section, dict[str, Any]]] = []
    for row in rows:
        course_id = courses[row.code].course_id
        values = {column: getattr(row, column) for column in SECTION_COLUMNS}
        section = stored_sections.get((course_id, row.section_no))
        if section is None:
            new_sections.append(Section(course_id=course_id, section_no=row.section_no, **values))
        elif _differs(section, values):
            section_changes.append((section, values))
    repository.insert_sections(session, new_sections)
    repository.update_sections(session, section_changes)

    return ImportCounts(
        courses=_counts(len(course_rows), len(new_courses), len(course_changes)),
        sections=_counts(len(rows), len(new_sections), len(section_changes)),
    )


def _differs(stored: Course | Section, values: dict[str, Any]) -> bool:
    return any(getattr(stored, column) != value for column, value in values.items())


def _counts(total: int, inserted: int, updated: int) -> Counts:
    return Counts(inserted=inserted, updated=updated, skipped=total - inserted - updated)
