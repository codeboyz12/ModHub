"""Courses, sections and course detail (SCRUM-19). Other features import only from this module."""

from app.courses.api import router
from app.courses.models import Course, CourseProgramme, Section
from app.courses.schemas import Counts, CourseCard, ImportCounts, SectionImport, SectionOut
from app.courses.service import upsert_courses

__all__ = [
    "Counts",
    "Course",
    "CourseCard",
    "CourseProgramme",
    "ImportCounts",
    "Section",
    "SectionImport",
    "SectionOut",
    "router",
    "upsert_courses",
]
