"""Response schema of GET /courses/search, as in docs/api/openapi.yaml."""

from pydantic import BaseModel

from app.courses import CourseCard


class SearchResponse(BaseModel):
    """Schema `SearchResponse`: one page of course cards and how many match in all pages."""

    items: list[CourseCard]
    total: int
    limit: int
    offset: int
