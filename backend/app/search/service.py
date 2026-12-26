"""Course search (SCRUM-21). The endpoint (T4) calls `search_courses`."""

from datetime import time

from sqlalchemy.orm import Session

from app.search import repository
from app.search.params import SearchParams
from app.search.repository import CoursePage

__all__ = ["CoursePage", "search_courses"]


def _window(text: str) -> tuple[time, time]:
    # SearchParams has already checked the HH:MM-HH:MM format and that start < end.
    start, end = text.split("-")
    return time.fromisoformat(start), time.fromisoformat(end)


def search_courses(session: Session, params: SearchParams) -> CoursePage:
    """One page of the courses that match `dept`, `day` and `time` (R3), and their total.

    A filter matches when one of its values matches; every filter sent must match; `day` and
    `time` must hold for the same section. `q` and `mode` are not used yet (T3, T4).
    """
    return repository.find_courses(
        session,
        departments=params.dept,
        days=params.day,
        windows=[_window(text) for text in params.time],
        limit=params.limit,
        offset=params.offset,
    )
