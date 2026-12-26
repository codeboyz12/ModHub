"""GET /auth/login and the mock provider endpoints (SCRUM-16 R3, R4; design §3 to §6)."""

import hashlib
from collections.abc import Iterator
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import User, seed_test_accounts
from app.auth.models import AuthSession
from app.main import create_app

COOKIE = "modhub_session"
LOGIN = "/api/auth/login"
ACCOUNTS = "/api/auth/mock/accounts"
MOCK_LOGIN = "/api/auth/mock/login"
ME = "/api/auth/me"
# A user in the database who is not a test account, such as a real student after SSO.
REAL_ID = "real-person-id"


@pytest.fixture
def client(app: FastAPI, auth_client) -> Iterator[TestClient]:
    with auth_client(app) as test_client:
        yield test_client


@pytest.fixture
def seeded(db_session: Session) -> None:
    db_session.add(User(external_id=REAL_ID, name="บุคคลจริง", role="student"))
    seed_test_accounts(db_session)
    db_session.commit()


def count_sessions(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(AuthSession))


# POST /auth/mock/login


@pytest.mark.parametrize(
    ("account_id", "name", "role"),
    [
        ("student1", "สมชาย ทดสอบ", "student"),
        ("instructor1", "อ.วิภา ทดสอบ", "instructor"),
        ("admin1", "ผู้ดูแล ทดสอบ", "admin"),
    ],
)
def test_login_sets_cookie_and_returns_user(
    client, db_session, seeded, account_id, name, role
) -> None:
    user_id = db_session.scalar(select(User.user_id).where(User.external_id == account_id))

    response = client.post(MOCK_LOGIN, json={"account_id": account_id})

    assert response.status_code == 200
    # The exact body, so no other field is returned.
    assert response.json() == {"id": str(user_id), "name": name, "role": role}
    value, *attributes = response.headers["set-cookie"].split("; ")
    assert value.startswith(f"{COOKIE}=") and len(value) > len(COOKIE) + 40
    # Exactly the attributes in the contract: no Domain and no Max-Age.
    assert {attribute.lower() for attribute in attributes} == {
        "httponly",
        "secure",
        "samesite=lax",
        "path=/",
    }
    # The client sends the cookie back, and a new request sees the committed session.
    assert client.get(ME).json() == response.json()


@pytest.mark.parametrize("account_id", ["nobody", REAL_ID, "Student1", " student1", "x" * 64])
def test_unknown_account_is_401_without_user_data(
    client, db_session, seeded, assert_problem, account_id
) -> None:
    response = client.post(MOCK_LOGIN, json={"account_id": account_id})

    body = assert_problem(response, 401, "unknown_account")
    assert set(body) == {"type", "title", "status", "detail", "instance", "code"}
    assert account_id not in response.text
    assert "บุคคลจริง" not in response.text
    assert "set-cookie" not in response.headers
    assert count_sessions(db_session) == 0


def test_test_account_that_is_not_seeded_is_401(client, assert_problem) -> None:
    response = client.post(MOCK_LOGIN, json={"account_id": "student1"})

    assert_problem(response, 401, "unknown_account")
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize(
    ("body", "name", "reason"),
    [
        ({}, "account_id", "is required"),
        ({"account_id": ""}, "account_id", "must be at least 1 characters"),
        ({"account_id": "secret" * 11}, "account_id", "must be at most 64 characters"),
        ({"account_id": "secret\x00"}, "account_id", "must not contain the NUL character"),
        ({"account_id": 12345}, "account_id", "must be a string"),
        ({"account_id": None}, "account_id", "must be a string"),
        (
            {"account_id": "student1", "secret": "secret"},
            "body",
            "has a field that is not allowed",
        ),
    ],
)
def test_invalid_body_is_400(
    client, db_session, seeded, assert_problem, body, name, reason
) -> None:
    response = client.post(MOCK_LOGIN, json=body)

    problem = assert_problem(response, 400, "validation_error")
    assert problem["invalid_params"] == [{"name": name, "in": "body", "reason": reason}]
    assert "secret" not in response.text
    assert "set-cookie" not in response.headers
    assert count_sessions(db_session) == 0


# GET /auth/mock/accounts


def test_lists_only_the_test_accounts(client, seeded) -> None:
    response = client.get(ACCOUNTS)

    assert response.status_code == 200
    # The exact body: no real user, no programme and no user_id.
    assert response.json() == {
        "items": [
            {"account_id": "student1", "name": "สมชาย ทดสอบ", "role": "student"},
            {"account_id": "student2", "name": "สุดา ตัวอย่าง", "role": "student"},
            {"account_id": "instructor1", "name": "อ.วิภา ทดสอบ", "role": "instructor"},
            {"account_id": "admin1", "name": "ผู้ดูแล ทดสอบ", "role": "admin"},
        ]
    }


def test_list_is_empty_before_the_seed(client) -> None:
    assert client.get(ACCOUNTS).json() == {"items": []}


# GET /auth/login


def test_login_redirects_to_the_account_picker(client) -> None:
    response = client.get(LOGIN)

    assert response.status_code == 302
    assert response.headers["location"] == "/login/mock?redirect_to=%2F"


@pytest.mark.parametrize(
    "redirect_to",
    [
        "/",
        "/courses?a=1&b=ก#x",
        "/a b+c",
        "/a%2Fb",  # already encoded: must not be decoded or encoded once too often
        "/a//b",
        "/x\r\nSet-Cookie: a=b",
        "/" + "a" * 2047,
    ],
)
def test_redirect_to_comes_back_unchanged(client, redirect_to) -> None:
    response = client.get(LOGIN, params={"redirect_to": redirect_to})

    assert response.status_code == 302
    location = urlsplit(response.headers["location"])
    assert (location.scheme, location.netloc, location.path) == ("", "", "/login/mock")
    assert location.fragment == ""
    assert parse_qs(location.query) == {"redirect_to": [redirect_to]}
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize(
    "redirect_to",
    [
        "",
        "//evil.example",
        "/\\evil.example",
        "https://evil.example",
        "evil.example",
        "\\evil.example",
        " /evil.example",
        "\n/evil.example",
    ],
)
def test_redirect_to_another_site_is_400(client, assert_problem, redirect_to) -> None:
    response = client.get(LOGIN, params={"redirect_to": redirect_to})

    problem = assert_problem(response, 400, "validation_error")
    assert problem["invalid_params"] == [
        {"name": "redirect_to", "in": "query", "reason": "must be a path on this site"}
    ]
    assert "evil" not in response.text
    assert "location" not in response.headers


def test_redirect_to_that_is_too_long_is_400(client, assert_problem) -> None:
    response = client.get(LOGIN, params={"redirect_to": "/" + "a" * 2048})

    problem = assert_problem(response, 400, "validation_error")
    assert problem["invalid_params"] == [
        {"name": "redirect_to", "in": "query", "reason": "must be at most 2048 characters"}
    ]


# Logs


def test_sign_in_logs_no_secret(capsys, caplog, client, seeded) -> None:
    create_app()  # attaches the log handler to the stdout that capsys reads

    with caplog.at_level("DEBUG"):
        token = client.post(MOCK_LOGIN, json={"account_id": "student1"}).cookies[COOKIE]
        client.post(MOCK_LOGIN, json={"account_id": "unknown-id"})
        client.post(MOCK_LOGIN, json={"account_id": "too-long-id" * 10})
        client.get(ACCOUNTS)

    captured = capsys.readouterr()
    logged = captured.out + captured.err + caplog.text
    assert captured.out.count(MOCK_LOGIN) >= 3
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    for secret in ("student1", "unknown-id", "too-long-id", token, token_hash):
        assert secret not in logged
