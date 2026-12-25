"""The query parameters of GET /courses/search, as docs/api/openapi.yaml describes them."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, StringConstraints

from app.shared.validation import (
    DEFAULT_LIMIT,
    DEFAULT_OFFSET,
    DayOfWeek,
    Limit,
    NoNul,
    Offset,
    SearchText,
    TimeWindow,
)


def _strip_or_none(text: str) -> str | None:
    return text.strip() or None


def _unique[T](values: list[T]) -> list[T]:
    # A dict keeps the order in which its keys were first added.
    return list(dict.fromkeys(values))


class SearchParams(BaseModel):
    """Take it as `Annotated[SearchParams, Query()]`. An unknown parameter is ignored.

    An empty list means that filter is not in use. A value sent twice counts once.
    """

    # SearchText runs first, so the 300 characters include the spaces that are then removed.
    q: Annotated[SearchText, AfterValidator(_strip_or_none)] | None = None
    # A code with no course, the empty one included, matches nothing and is not an error.
    dept: Annotated[
        list[Annotated[str, StringConstraints(max_length=32), NoNul]], AfterValidator(_unique)
    ] = []
    day: Annotated[list[DayOfWeek], AfterValidator(_unique)] = []
    time: Annotated[list[TimeWindow], AfterValidator(_unique)] = []
    mode: Literal["keyword", "semantic"] = "keyword"
    limit: Limit = DEFAULT_LIMIT
    offset: Offset = DEFAULT_OFFSET
