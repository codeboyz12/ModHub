"""Sign-in, sessions and roles (SCRUM-16). Other features import only from this module."""

from app.auth.api import mock_router, router
from app.auth.dependencies import get_current_user, get_optional_user, require_role
from app.auth.models import User
from app.auth.service import get_instructor_ids, seed_demo_people, seed_test_accounts

__all__ = [
    "User",
    "get_current_user",
    "get_instructor_ids",
    "get_optional_user",
    "mock_router",
    "require_role",
    "router",
    "seed_demo_people",
    "seed_test_accounts",
]
