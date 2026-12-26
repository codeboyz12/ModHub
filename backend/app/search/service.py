"""Course search (SCRUM-21). The endpoint (T4) calls `search_courses`."""

from datetime import time

from sqlalchemy.orm import Session

from app.search import repository
from app.search.params import SearchParams
from app.search.repository import CoursePage
from app.shared.thai_text import normalize

__all__ = ["CoursePage", "search_courses"]


def _window(text: str) -> tuple[time, time]:
    # SearchParams has already checked the HH:MM-HH:MM format and that start < end.
    start, end = text.split("-")
    return time.fromisoformat(start), time.fromisoformat(end)


def search_courses(session: Session, params: SearchParams) -> CoursePage:
    """One page of the courses that match `q` (R2), `dept`, `day` and `time` (R3), and their total.

    `q` is normalised like the imported course text, so the same Thai text matches however it was
    typed; its words may match different fields (R4 adds the filters on top). A filter matches when
    one of its values matches; every filter sent must match; `day` and `time` must hold for the same
    section. `mode` is not used yet (T4).
    """
    # A `q` of only zero-width characters normalises to "": no keyword, as if `q` were not sent.
    keyword = normalize(params.q) if params.q else ""
    return repository.find_courses(
        session,
        keyword=keyword or None,
        departments=params.dept,
        days=params.day,
        windows=[_window(text) for text in params.time],
        limit=params.limit,
        offset=params.offset,
    )
