"""HTTP layer of sign-in and sessions: /api/auth/*, as in docs/api/openapi.yaml."""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from app.auth import service
from app.auth.dependencies import SESSION_COOKIE, DbSession, SessionToken, get_current_user
from app.auth.models import User

router = APIRouter(prefix="/auth", tags=["auth"])

# Setting and clearing the cookie must use the same attributes, or the browser keeps the old one.
COOKIE_ATTRIBUTES: dict[str, Any] = {
    "key": SESSION_COOKIE,
    "path": "/",
    "httponly": True,
    "secure": True,
    "samesite": "lax",
}


class CurrentUser(BaseModel):
    """Schema `CurrentUser` in the contract. Never add `programme` or `external_id`."""

    id: str
    name: str
    role: Literal["student", "instructor", "admin"]


@router.get("/me")
def get_me(user: Annotated[User, Depends(get_current_user)]) -> CurrentUser:
    return CurrentUser(id=str(user.user_id), name=user.name, role=user.role)


@router.post("/logout", status_code=204)
def logout(token: SessionToken, session: DbSession, response: Response) -> None:
    """204 with or without a session, so a double click never shows an error."""
    if token is not None:
        service.end_session(session, token)
    response.delete_cookie(**COOKIE_ATTRIBUTES)
