"""Course search (SCRUM-21): the business logic behind GET /courses/search."""

from datetime import time

from sqlalchemy.orm import Session

from app.auth import User
from app.courses import Course, CourseCard, SectionOut
from app.search import repository
from app.search.params import SearchParams
from app.search.repository import SectionRow
from app.search.schemas import SearchResponse
from app.shared.errors import NotImplementedYetError
from app.shared.thai_text import normalize


def _window(text: str) -> tuple[time, time]:
    # SearchParams has already checked the HH:MM-HH:MM format and that start < end.
    start, end = text.split("-")
    return time.fromisoformat(start), time.fromisoformat(end)


def _card(course: Course, sections: list[SectionRow]) -> CourseCard:
    return CourseCard(
        course_id=course.course_id,
        code=course.code,
        name_th=course.name_th,
        name_en=course.name_en,
        department=course.department,
        credits=course.credits,
        # No review can be written in Sprint 1, so there is no rating yet, as on the course
        # detail (SCRUM-19 design §3). SCRUM-31 fills these from the reviews table.
        average_rating=None,
        review_count=0,
        sections=[
            SectionOut(
                section_id=section.section_id,
                section_no=section.section_no,
                instructor_name=instructor_name,
                day_of_week=section.day_of_week,
                start_time=section.start_time,
                end_time=section.end_time,
            )
            for section, instructor_name in sections
        ],
    )


def _visible_programme(caller: User | None) -> str | None:
    """The programme whose courses the caller sees, or None when the caller sees every course.

    Only a student with a known programme is limited (R14). Instructors, admins, students without
    a programme and visitors see every course (R15); an expired session counts as a visitor.
    """
    if caller is not None and caller.role == "student":
        return caller.programme
    return None


def search_courses(
    session: Session, params: SearchParams, *, caller: User | None
) -> SearchResponse:
    """One page of course cards that match `q` (R2), `dept`, `day` and `time` (R3), and their total.

    `q` is normalised like the imported course text, so the same Thai text matches however it was
    typed; its words may match different fields (R4 adds the filters on top). A filter matches when
    one of its values matches; every filter sent must match; `day` and `time` must hold for the same
    section, and a card lists only the sections that match. A signed-in student with a programme
    gets only the courses open to it (R14, R15). `mode=semantic` is a 501 until SCRUM-23 builds
    it (R12).
    """
    if params.mode == "semantic":
        raise NotImplementedYetError("Semantic search is not available yet. Use mode=keyword.")

    # A `q` of only zero-width characters normalises to "": no keyword, as if `q` were not sent.
    keyword = normalize(params.q) if params.q else ""
    page = repository.find_courses(
        session,
        keyword=keyword or None,
        departments=params.dept,
        days=params.day,
        windows=[_window(text) for text in params.time],
        programme=_visible_programme(caller),
        limit=params.limit,
        offset=params.offset,
    )
    return SearchResponse(
        items=[_card(course, sections) for course, sections in page.items],
        total=page.total,
        limit=params.limit,
        offset=params.offset,
    )
