"""The role guard and GET /instructor/ping (SCRUM-16 R10 to R12; design §5 to §7)."""

from collections.abc import Iterator

import pytest
from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth import User, require_role, seed_test_accounts

PING = "/api/instructor/ping"
GUARDED = "/api/test/instructor-only"
ADMIN = "/api/test/admin-only"


def guarded_router(path: str, role: str) -> APIRouter:
    """A test-only router. Its endpoint says nothing about the guard, like a real new one."""
    router = APIRouter(dependencies=[Depends(require_role(role))])

    @router.get(path)
    def endpoint(number: int = 0) -> dict[str, int]:
        return {"number": number}

    return router


@pytest.fixture
def client(app: FastAPI, db_session: Session, auth_client) -> Iterator[TestClient]:
    """The real app with the test accounts, plus the two test-only routers."""
    seed_test_accounts(db_session)
    db_session.commit()
    app.include_router(guarded_router(GUARDED, "instructor"))
    app.include_router(guarded_router(ADMIN, "admin"))
    with auth_client(app) as test_client:
        yield test_client


def sign_in(client: TestClient, account_id: str) -> None:
    response = client.post("/api/auth/mock/login", json={"account_id": account_id})
    assert response.status_code == 200


def set_role(session: Session, account_id: str, role: str) -> None:
    session.execute(update(User).where(User.external_id == account_id).values(role=role))
    session.commit()


# GET /instructor/ping


def test_visitor_is_401(client, assert_problem) -> None:
    assert_problem(client.get(PING), 401, "not_authenticated")


def test_instructor_is_let_in(client) -> None:
    sign_in(client, "instructor1")

    response = client.get(PING)

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("account_id", ["student1", "admin1"])
def test_other_roles_are_403_without_user_data(
    client, db_session, assert_problem, account_id
) -> None:
    sign_in(client, account_id)
    user = db_session.scalars(select(User).where(User.external_id == account_id)).one()

    response = client.get(PING)

    body = assert_problem(response, 403, "forbidden")
    assert body["detail"] == "You do not have permission to do this."
    # The parsed body, because JSON may escape the Thai name.
    for value in (user.name, str(user.user_id), user.external_id, user.role):
        assert value not in str(body)


# Any guarded router


@pytest.mark.parametrize(
    ("account_id", "status", "code"),
    [
        (None, 401, "not_authenticated"),
        ("student1", 403, "forbidden"),
        ("admin1", 403, "forbidden"),
        # The value really is invalid: whoever passes the guard gets the 400.
        ("instructor1", 400, "validation_error"),
    ],
)
def test_role_is_checked_before_the_query(client, assert_problem, account_id, status, code) -> None:
    if account_id:
        sign_in(client, account_id)

    assert_problem(client.get(GUARDED, params={"number": "abc"}), status, code)


def test_instructor_is_denied_on_admin_router(client, assert_problem) -> None:
    sign_in(client, "instructor1")
    assert_problem(client.get(ADMIN), 403, "forbidden")

    sign_in(client, "admin1")
    assert client.get(ADMIN).status_code == 200


def test_role_is_read_from_the_database_on_every_request(
    client, db_session, assert_problem
) -> None:
    sign_in(client, "instructor1")
    assert client.get(PING).status_code == 200

    # The same cookie all the time: only the database changes.
    set_role(db_session, "instructor1", "student")
    assert_problem(client.get(PING), 403, "forbidden")

    set_role(db_session, "instructor1", "instructor")
    assert client.get(PING).status_code == 200
