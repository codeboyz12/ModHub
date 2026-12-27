"""HTTP layer of sign-in and sessions: /api/auth/*, as in docs/api/openapi.yaml."""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import RedirectResponse
from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints
from pydantic_core import PydanticCustomError

from app.auth import service
from app.auth.dependencies import SESSION_COOKIE, DbSession, SessionToken, get_current_user
from app.auth.models import User
from app.shared.validation import NoNul

router = APIRouter(prefix="/auth", tags=["auth"])
# Exists only while the login provider is the mock one: create_app leaves it out under SSO.
mock_router = APIRouter(prefix="/auth/mock", tags=["auth"])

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


def _to_current_user(user: User) -> CurrentUser:
    return CurrentUser(id=str(user.user_id), name=user.name, role=user.role)


def _check_site_path(value: str) -> str:
    # The contract's pattern ^/(?![/\\]), written out because Pydantic has no look-ahead.
    if not value.startswith("/") or value.startswith(("//", "/\\")):
        raise PydanticCustomError("site_path", "must be a path on this site")
    return value


class LoginParams(BaseModel):
    redirect_to: Annotated[
        str, StringConstraints(max_length=2048), AfterValidator(_check_site_path)
    ] = "/"


class MockAccount(BaseModel):
    """`account_id` is the external_id. Only test accounts may show it (docs/erd.md)."""

    account_id: str
    name: str
    role: Literal["student", "instructor", "admin"]


class MockAccountList(BaseModel):
    items: list[MockAccount]


class MockLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    account_id: Annotated[str, StringConstraints(min_length=1, max_length=64), NoNul]


@router.get("/login", status_code=302)
def start_login(params: Annotated[LoginParams, Query()]) -> RedirectResponse:
    return RedirectResponse(service.get_login_url(params.redirect_to), status_code=302)


@mock_router.get("/accounts")
def list_mock_accounts(session: DbSession) -> MockAccountList:
    return MockAccountList(
        items=[
            MockAccount(account_id=user.external_id, name=user.name, role=user.role)
            for user in service.list_test_accounts(session)
        ]
    )


@mock_router.post("/login")
def mock_login(body: MockLoginRequest, session: DbSession, response: Response) -> CurrentUser:
    user, token = service.sign_in_test_account(session, body.account_id)
    response.set_cookie(value=token, **COOKIE_ATTRIBUTES)
    return _to_current_user(user)


@router.get("/me")
def get_me(user: Annotated[User, Depends(get_current_user)]) -> CurrentUser:
    return _to_current_user(user)


@router.post("/logout", status_code=204)
def logout(token: SessionToken, session: DbSession, response: Response) -> None:
    """204 with or without a session, so a double click never shows an error."""
    if token is not None:
        service.end_session(session, token)
    response.delete_cookie(**COOKIE_ATTRIBUTES)
