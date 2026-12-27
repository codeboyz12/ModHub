"""The course search query (SCRUM-21 design §3). Every SQL statement of search lives here."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import time

from sqlalchemy import ColumnElement, and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.auth import User
from app.courses import Course, CourseProgramme, Section

# The fields a keyword is looked for in, apart from the instructor name (SCRUM-21 Q2).
_TEXT_FIELDS = (Course.code, Course.name_th, Course.name_en)


# A section with its instructor's name, None when it has no instructor.
SectionRow = tuple[Section, str | None]


@dataclass(frozen=True)
class CoursePage:
    """One page of matching courses, in order, each with the sections that matched it."""

    items: list[tuple[Course, list[SectionRow]]]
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


def _word_matches(word: str, section_matches: ColumnElement[bool] | None) -> ColumnElement[bool]:
    """The course's code, Thai or English name, or the instructor of one of its sections contains
    `word`, in any case. With `day` or `time`, that section must also match them, so the card
    lists a section of the instructor searched for. `%`, `_` and `\\` in `word` are ordinary
    characters (autoescape)."""
    taught_by = (
        select(Section.section_id)
        .join(User, User.user_id == Section.instructor_id)
        .where(Section.course_id == Course.course_id, User.name.icontains(word, autoescape=True))
    )
    if section_matches is not None:
        taught_by = taught_by.where(section_matches)
    return or_(
        *(field.icontains(word, autoescape=True) for field in _TEXT_FIELDS), taught_by.exists()
    )


def _rank(keyword: str) -> ColumnElement[int]:
    """Smaller comes first (Q7): 0 the exact code, 1 code or a name starts with the whole
    keyword, 2 code or a name contains it, 3 every other match."""
    return case(
        (func.lower(Course.code) == func.lower(keyword), 0),
        (or_(*(field.istartswith(keyword, autoescape=True) for field in _TEXT_FIELDS)), 1),
        (or_(*(field.icontains(keyword, autoescape=True) for field in _TEXT_FIELDS)), 2),
        else_=3,
    )


def find_courses(
    session: Session,
    *,
    keyword: str | None,
    departments: Sequence[str],
    days: Sequence[int],
    windows: Sequence[tuple[time, time]],
    programme: str | None,
    limit: int,
    offset: int,
) -> CoursePage:
    """Courses that match `keyword`, are in one of `departments`, and have a section that
    matches `days` and `windows`. With a `programme`, only the courses open to it or open to
    all; the total counts only those.

    `keyword` is already normalised, with single spaces; every word of it must match some field.
    None, or an empty sequence, means that filter is not used. With a keyword, courses come in
    rank order, then `code` order; without one, in `code` order. `code` is unique, so paging
    never skips or repeats a course.
    """
    section_matches = _section_matches(days, windows)
    query = select(Course)
    if keyword:
        # A word sent twice adds nothing, so it counts once: one condition per distinct word.
        words = dict.fromkeys(keyword.split(" "))
        query = query.where(*(_word_matches(word, section_matches) for word in words))
    if departments:
        query = query.where(Course.department.in_(departments))
    if section_matches is not None:
        # EXISTS, not a join: a course with two matching sections is still one course.
        query = query.where(
            select(Section.section_id)
            .where(Section.course_id == Course.course_id, section_matches)
            .exists()
        )
    if programme is not None:
        # A course without any course_programmes row is open to every programme (ADR 0005).
        open_to = select(CourseProgramme.course_id).where(
            CourseProgramme.course_id == Course.course_id
        )
        query = query.where(
            or_(~open_to.exists(), open_to.where(CourseProgramme.programme == programme).exists())
        )

    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    order = (_rank(keyword), Course.code) if keyword else (Course.code,)
    courses = list(session.scalars(query.order_by(*order).limit(limit).offset(offset)))

    # One query for the sections of the whole page, with their instructors' names.
    sections: dict[int, list[SectionRow]] = {course.course_id: [] for course in courses}
    if courses:
        section_query = (
            select(Section, User.name)
            .outerjoin(User, User.user_id == Section.instructor_id)
            .where(Section.course_id.in_(list(sections)))
        )
        if section_matches is not None:
            section_query = section_query.where(section_matches)
        section_query = section_query.order_by(
            Section.day_of_week, Section.start_time, Section.section_no, Section.section_id
        )
        for section, instructor_name in session.execute(section_query):
            sections[section.course_id].append((section, instructor_name))

    return CoursePage(
        items=[(course, sections[course.course_id]) for course in courses], total=total
    )
