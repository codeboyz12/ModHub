"""Health check feature. Other code imports it only through this module."""

from app.health.api import router

__all__ = ["router"]
