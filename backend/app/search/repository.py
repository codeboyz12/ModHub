"""The course search query (SCRUM-21 design §3). Every SQL statement of search lives here."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import time

from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.orm import Session

from app.courses import Course, Section


@dataclass(frozen=True)
class CoursePage:
    """One page of matching courses, in order, each with the sections that matched it."""

    items: list[tuple[Course, list[Section]]]
    # Matching courses in all pages together.
    total: int


def _section_matches(
    days: Sequence[int], windows: Sequence[tuple[time, time]]
) -> ColumnElement[bool] | None:
    """The `day` and `time` conditions on one section, or None when neither filter is used."""
    conditions: list[ColumnElement[bool]] = []
    if days:
        conditions.append(Section.day_of_week.in_(days))
    if windows:
        # Inside a range: starts at or after its start and ends at or before its end.
        conditions.append(
            or_(*(and_(Section.start_time >= s, Section.end_time <= e) for s, e in windows))
        )
    return and_(*conditions) if conditions else None


def find_courses(
    session: Session,
    *,
    departments: Sequence[str],
    days: Sequence[int],
    windows: Sequence[tuple[time, time]],
    limit: int,
    offset: int,
) -> CoursePage:
    """Courses in one of `departments` with a section that matches `days` and `windows`.

    An empty sequence means that filter is not used. Courses come in `code` order, which is
    unique, so paging never skips or repeats a course; keyword ranking goes in front of it.
    """
    section_matches = _section_matches(days, windows)
    query = select(Course)
    if departments:
        query = query.where(Course.department.in_(departments))
    if section_matches is not None:
        # EXISTS, not a join: a course with two matching sections is still one course.
        query = query.where(
            select(Section.section_id)
            .where(Section.course_id == Course.course_id, section_matches)
            .exists()
        )

    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    courses = list(session.scalars(query.order_by(Course.code).limit(limit).offset(offset)))

    sections: dict[int, list[Section]] = {course.course_id: [] for course in courses}
    if courses:
        section_query = select(Section).where(Section.course_id.in_(list(sections)))
        if section_matches is not None:
            section_query = section_query.where(section_matches)
        section_query = section_query.order_by(
            Section.day_of_week, Section.start_time, Section.section_no, Section.section_id
        )
        for section in session.scalars(section_query):
            sections[section.course_id].append(section)

    return CoursePage(
        items=[(course, sections[course.course_id]) for course in courses], total=total
    )
