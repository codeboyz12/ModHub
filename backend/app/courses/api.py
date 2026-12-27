"""HTTP layer of courses: GET /api/courses/departments and /api/courses/{course_id}.

As in docs/api/openapi.yaml.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.courses import service
from app.courses.schemas import CourseDetail, DepartmentList
from app.shared.db import get_session

router = APIRouter(tags=["courses"])

# The contract's int64 with minimum 1. The upper bound is the largest PostgreSQL bigint, so a
# larger number is a 400 and never reaches the database.
CourseId = Annotated[int, Path(ge=1, le=2**63 - 1)]


# Declared before /courses/{course_id}: routes match in order, and "departments" would
# otherwise be read as a course_id and answer 400.
@router.get("/courses/departments")
def list_departments(session: Annotated[Session, Depends(get_session)]) -> DepartmentList:
    return service.list_departments(session)


@router.get("/courses/{course_id}")
def get_course(
    course_id: CourseId, session: Annotated[Session, Depends(get_session)]
) -> CourseDetail:
    return service.get_course_detail(session, course_id)
