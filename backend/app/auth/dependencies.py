"""Who is calling: the FastAPI dependencies that read the session cookie (SCRUM-16 design §2)."""

from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import Depends
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.auth import service
from app.auth.models import User
from app.shared.db import get_session
from app.shared.errors import ForbiddenError, NotAuthenticatedError

SESSION_COOKIE = "modhub_session"

# The cookie value, or None when the cookie is missing or empty.
SessionToken = Annotated[str | None, Depends(APIKeyCookie(name=SESSION_COOKIE, auto_error=False))]
DbSession = Annotated[Session, Depends(get_session)]


def get_optional_user(token: SessionToken, session: DbSession) -> User | None:
    """The signed-in user, or None. For public endpoints that also serve visitors."""
    if token is None:
        return None  # No query: `session` connects only when it is used.
    return service.get_session_user(session, token)


def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    """The signed-in user, or 401 `not_authenticated`."""
    if user is None:
        raise NotAuthenticatedError("Authentication is required.")
    return user


def require_role(role: Literal["student", "instructor", "admin"]) -> Callable[[User], User]:
    """A dependency that lets only this role in: 401 without a session, 403 for any other role.

    Put it on the router, `APIRouter(dependencies=[Depends(require_role("instructor"))])`, so no
    endpoint can forget it (SCRUM-16 design §6). An admin is not let in everywhere.
    """

    def check_role(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role != role:
            # Fixed text: never say who the caller is or which role they have.
            raise ForbiddenError("You do not have permission to do this.")
        return user

    return check_role
