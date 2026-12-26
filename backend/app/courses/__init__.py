"""Courses, sections and course detail (SCRUM-19). Other features import only from this module."""

from app.courses.api import router
from app.courses.models import Course, Section
from app.courses.schemas import CourseCard, SectionOut

__all__ = ["Course", "CourseCard", "Section", "SectionOut", "router"]
