"""Courses, sections and course detail (SCRUM-19). Other features import only from this module."""

from app.courses.api import router
from app.courses.schemas import CourseCard, Section

__all__ = ["CourseCard", "Section", "router"]
