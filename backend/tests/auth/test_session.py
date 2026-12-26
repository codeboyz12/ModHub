"""Sessions, GET /auth/me and POST /auth/logout (SCRUM-16 R5 to R8, R15; design §4 to §7)."""

import hashlib
import traceback
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.auth import User, get_optional_user, service
from app.auth.models import AuthSession
from app.main import create_app
from app.shared.db import get_session

COOKIE = "modhub_session"
ME = "/api/auth/me"
LOGOUT = "/api/auth/logout"
OPTIONAL = "/api/test/optional-user"
# The cookie is Secure, so the client must talk https.
BASE_URL = "https://testserver"


@pytest.fixture
def client(app: FastAPI, db_session: Session) -> Iterator[TestClient]:
    """The real app on the test database, plus a test-only route that uses get_optional_user.

    Each request gets its own session, as in production: what a request does not commit is
    rolled back when it ends, and the next request reads every row again.
    """
    connection = db_session.connection()

    def new_session() -> Iterator[Session]:
        with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
            yield session

    @app.get(OPTIONAL)
    def optional_user(user: Annotated[User | None, Depends(get_optional_user)]) -> dict:
        return {"name": user.name if user else None}

    app.dependency_overrides[get_session] = new_session
    with TestClient(app, base_url=BASE_URL) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def add_user(session: Session, external_id: str = "secret-account", **values: str) -> User:
    user = User(external_id=external_id, **{"name": "สมชาย ทดสอบ", "role": "student", **values})
    session.add(user)
    session.commit()
    return user


def sign_in(session: Session, user: User) -> str:
    token = service.create_session(session, user.user_id)
    session.commit()
    return token


def expire(session: Session, token: str) -> None:
    session.execute(
        update(AuthSession)
        .where(AuthSession.token_hash == sha256(token))
        .values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
    )
    session.commit()


def sha256(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def cookie(token: str) -> dict[str, str]:
    """Sent by hand, so a cookie the server cleared can be sent again."""
    return {"Cookie": f"{COOKIE}={token}"}


def stored_hashes(session: Session) -> set[str]:
    return set(session.scalars(select(AuthSession.token_hash)))


# GET /auth/me


def test_me_returns_the_caller(client, db_session) -> None:
    user = add_user(db_session, role="instructor")
    add_user(db_session, "someone-else", name="คนอื่น")

    response = client.get(ME, headers=cookie(sign_in(db_session, user)))

    assert response.status_code == 200
    # The exact body, so no other field is returned.
    assert response.json() == {
        "id": str(user.user_id),
        "name": "สมชาย ทดสอบ",
        "role": "instructor",
    }


def test_me_does_not_return_the_programme(client, db_session) -> None:
    user = add_user(db_session, programme="SECRET-PROGRAMME")

    response = client.get(ME, headers=cookie(sign_in(db_session, user)))

    assert response.status_code == 200
    assert "programme" not in response.text.lower()
    assert "external_id" not in response.text
    assert user.external_id not in response.text


@pytest.mark.parametrize("headers", [{}, cookie(""), cookie("unknown-token")])
def test_me_without_session_is_401(client, assert_problem, headers) -> None:
    assert_problem(client.get(ME, headers=headers), 401, "not_authenticated")


def test_expired_session_is_401(client, db_session, assert_problem) -> None:
    token = sign_in(db_session, add_user(db_session))
    assert client.get(ME, headers=cookie(token)).status_code == 200

    expire(db_session, token)

    assert_problem(client.get(ME, headers=cookie(token)), 401, "not_authenticated")


def test_role_is_read_on_every_request(client, db_session) -> None:
    user = add_user(db_session, role="student")
    token = sign_in(db_session, user)
    assert client.get(ME, headers=cookie(token)).json()["role"] == "student"

    user.role = "instructor"
    db_session.commit()

    assert client.get(ME, headers=cookie(token)).json()["role"] == "instructor"


def test_no_cookie_makes_no_query(app, client, assert_problem) -> None:
    # A session without a database: any query would raise an error.
    app.dependency_overrides[get_session] = lambda: Session()

    assert_problem(client.get(ME), 401, "not_authenticated")
    assert client.get(OPTIONAL).json() == {"name": None}
    assert client.post(LOGOUT).status_code == 204


# POST /auth/logout


def test_logout_clears_cookie(client, db_session) -> None:
    token = sign_in(db_session, add_user(db_session))

    response = client.post(LOGOUT, headers=cookie(token))

    assert response.status_code == 204
    assert response.content == b""
    assert_clears_cookie(response)


def test_old_cookie_is_401_after_logout(client, db_session, assert_problem) -> None:
    user = add_user(db_session)
    token = sign_in(db_session, user)
    other_device = sign_in(db_session, user)

    assert client.post(LOGOUT, headers=cookie(token)).status_code == 204

    assert_problem(client.get(ME, headers=cookie(token)), 401, "not_authenticated")
    # Only this session ended.
    assert stored_hashes(db_session) == {sha256(other_device)}
    assert client.get(ME, headers=cookie(other_device)).status_code == 200


@pytest.mark.parametrize("headers", [{}, cookie("unknown-token")])
def test_logout_without_session_is_204(client, headers) -> None:
    response = client.post(LOGOUT, headers=headers)

    assert response.status_code == 204
    assert_clears_cookie(response)


def assert_clears_cookie(response) -> None:
    value, *attributes = response.headers["set-cookie"].split("; ")
    assert value in (f"{COOKIE}=", f'{COOKIE}=""')
    lowered = {attribute.lower() for attribute in attributes}
    # The attributes the cookie is created with (design §6), or the browser may keep it.
    assert {"httponly", "secure", "samesite=lax", "path=/", "max-age=0"} <= lowered
    assert not any(attribute.startswith("domain") for attribute in lowered)


# get_optional_user


def test_optional_user_is_the_caller(client, db_session) -> None:
    token = sign_in(db_session, add_user(db_session))

    assert client.get(OPTIONAL, headers=cookie(token)).json() == {"name": "สมชาย ทดสอบ"}


@pytest.mark.parametrize("state", ["no cookie", "unknown", "expired", "logged out"])
def test_optional_user_is_none_without_session(client, db_session, state) -> None:
    token = sign_in(db_session, add_user(db_session))
    headers = cookie(token)
    if state == "no cookie":
        headers = {}
    elif state == "unknown":
        headers = cookie("unknown-token")
    elif state == "expired":
        expire(db_session, token)
    else:
        client.post(LOGOUT, headers=headers)

    response = client.get(OPTIONAL, headers=headers)

    assert response.status_code == 200
    assert response.json() == {"name": None}


# Creating a session


def test_database_never_holds_the_token(db_session) -> None:
    token = sign_in(db_session, add_user(db_session))

    row = db_session.execute(select(AuthSession.__table__)).one()

    assert len(token) >= 43  # 32 random bytes in base64url
    assert row.token_hash == sha256(token)
    assert not any(token in str(value) for value in row)


def test_session_lasts_8_hours_and_is_not_renewed(client, db_session) -> None:
    before = datetime.now(UTC)
    token = sign_in(db_session, add_user(db_session))
    after = datetime.now(UTC)

    expires_at = db_session.scalar(select(AuthSession.expires_at))
    assert before + timedelta(hours=8) <= expires_at <= after + timedelta(hours=8)

    assert client.get(ME, headers=cookie(token)).status_code == 200
    assert db_session.scalar(select(AuthSession.expires_at)) == expires_at


def test_new_session_deletes_only_the_users_expired_ones(db_session) -> None:
    user = add_user(db_session)
    other = add_user(db_session, "someone-else")
    old, live, others_old = (sign_in(db_session, owner) for owner in (user, user, other))
    expire(db_session, old)
    expire(db_session, others_old)

    new = sign_in(db_session, user)

    assert stored_hashes(db_session) == {sha256(live), sha256(others_old), sha256(new)}


# Logs


def test_database_error_does_not_show_the_hash(db_session, monkeypatch) -> None:
    # PostgreSQL itself writes the key into "DETAIL: Key (token_hash)=(...) already exists",
    # which hide_parameters does not hide. The 500 handler logs the whole trace.
    monkeypatch.setattr(service.secrets, "token_urlsafe", lambda size: "same-token")
    user = add_user(db_session)
    sign_in(db_session, user)

    with pytest.raises(RuntimeError) as error:
        with db_session.begin_nested():
            service.create_session(db_session, user.user_id)

    trace = "".join(traceback.format_exception(error.value))
    assert "session" in str(error.value)
    assert sha256("same-token") not in trace
    assert "same-token" not in trace
    assert str(user.user_id) not in trace
    assert db_session.scalar(select(func.count()).select_from(AuthSession)) == 1


def test_requests_log_no_secret(capsys, caplog, client, db_session) -> None:
    create_app()  # attaches the log handler to the stdout that capsys reads
    user = add_user(db_session)
    token = sign_in(db_session, user)

    with caplog.at_level("DEBUG"):
        client.get(ME, headers=cookie(token))
        client.post(LOGOUT, headers=cookie(token))
        client.get(ME, headers=cookie(token))

    captured = capsys.readouterr()
    logged = captured.out + captured.err + caplog.text
    assert ME in captured.out and LOGOUT in captured.out
    for secret in (token, sha256(token), user.external_id):
        assert secret not in logged
