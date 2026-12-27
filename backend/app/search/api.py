"""HTTP layer of search: GET /api/courses/search, as in docs/api/openapi.yaml."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import User, get_optional_user
from app.search import service
from app.search.params import SearchParams
from app.search.schemas import SearchResponse
from app.shared.db import get_session

router = APIRouter(tags=["search"])


# create_app mounts this router before the courses router: otherwise "search" is read as a
# course_id and answers 400 (SCRUM-19 design §3).
@router.get("/courses/search")
def search_courses(
    params: Annotated[SearchParams, Query()],
    session: Annotated[Session, Depends(get_session)],
    # Optional: a visitor and an expired session are both served, never a 401 (R15).
    caller: Annotated[User | None, Depends(get_optional_user)],
) -> SearchResponse:
    return service.search_courses(session, params, caller=caller)
