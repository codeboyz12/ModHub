"""Endpoints only instructors may call. Other features import only from this module."""

from app.instructor.api import router

__all__ = ["router"]
