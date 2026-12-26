"""Response schemas of the courses feature, as in docs/api/openapi.yaml.

Search builds its result cards with `CourseCard`, imported from `app.courses` (SCRUM-21/T4).
"""

from datetime import time
from typing import Annotated

from pydantic import BaseModel, PlainSerializer

# A timetable time (Asia/Bangkok), sent as HH:MM like the contract's `Section` times.
SectionTime = Annotated[
    time, PlainSerializer(lambda value: value.strftime("%H:%M"), return_type=str)
]


class SectionOut(BaseModel):
    """Schema `Section`. Named `SectionOut` so it does not clash with the `Section` table.

    The instructor is named, never identified by a user id.
    """

    section_id: int
    section_no: str
    instructor_name: str | None
    day_of_week: int
    start_time: SectionTime
    end_time: SectionTime


class CourseCard(BaseModel):
    """Schema `CourseCard`: what one course card shows."""

    course_id: int
    code: str
    name_th: str
    name_en: str | None
    department: str
    credits: int
    average_rating: float | None
    review_count: int
    sections: list[SectionOut]


class CourseDetail(CourseCard):
    """Schema `CourseDetail`: the card plus the description. `sections` lists every section."""

    detail: str | None


class DepartmentList(BaseModel):
    """Schema `DepartmentList`: the department codes of the search filter."""

    items: list[str]
