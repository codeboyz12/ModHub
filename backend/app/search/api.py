"""HTTP layer of search: GET /api/courses/search, as in docs/api/openapi.yaml."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.search import service
from app.search.params import SearchParams
from app.search.schemas import SearchResponse
from app.shared.db import get_session

router = APIRouter(tags=["search"])


# create_app mounts this router before the courses router: otherwise "search" is read as a
# course_id and answers 400 (SCRUM-19 design §3).
@router.get("/courses/search")
def search_courses(
    params: Annotated[SearchParams, Query()], session: Annotated[Session, Depends(get_session)]
) -> SearchResponse:
    return service.search_courses(session, params)
