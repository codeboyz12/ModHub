"""Switching the login provider is a setting only (SCRUM-16 R9; design §3)."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.auth import User, service
from app.main import create_app
from app.shared.config import get_settings

SSO_URL = "https://sso.example/authorize?client_id=modhub&scope=openid%20profile"
ACCOUNTS = "/api/auth/mock/accounts"
MOCK_LOGIN = "/api/auth/mock/login"
ME = "/api/auth/me"
JSON = {"Content-Type": "application/json"}


@pytest.fixture(autouse=True)
def fresh_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Settings are read once per process, so read them again for each test and after it."""
    for name in ("APP_ENV", "AUTH_PROVIDER", "SSO_LOGIN_URL"):
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def sso(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTH_PROVIDER", "sso")
    monkeypatch.setenv("SSO_LOGIN_URL", SSO_URL)


@pytest.fixture
def client(sso, auth_client) -> Iterator[TestClient]:
    with auth_client(create_app()) as test_client:
        yield test_client


def test_login_redirects_to_the_sso_url(client) -> None:
    response = client.get("/api/auth/login", params={"redirect_to": "/courses"})

    assert response.status_code == 302
    assert response.headers["location"] == SSO_URL


def test_redirect_to_is_still_checked(client, assert_problem) -> None:
    response = client.get("/api/auth/login", params={"redirect_to": "//evil.example"})

    assert_problem(response, 400, "validation_error")


@pytest.mark.parametrize(
    ("method", "path", "request_body"),
    [
        ("GET", ACCOUNTS, {}),
        ("POST", MOCK_LOGIN, {"json": {"account_id": "student1"}}),
        ("POST", MOCK_LOGIN, {}),
        ("POST", MOCK_LOGIN, {"json": {"account_id": "", "extra": 1}}),
        ("POST", MOCK_LOGIN, {"content": b"{broken", "headers": JSON}),
        ("POST", MOCK_LOGIN, {"content": b"\xff\xfe", "headers": JSON}),
        ("GET", MOCK_LOGIN, {}),
    ],
)
def test_mock_endpoints_are_404(client, assert_problem, method, path, request_body) -> None:
    # Invalid input too: a 400 would show that the endpoint exists.
    response = client.request(method, path, **request_body)

    assert_problem(response, 404, "not_found")
    assert "set-cookie" not in response.headers


def test_me_and_logout_are_unchanged(client, db_session, assert_problem) -> None:
    user = User(external_id="sso-subject", name="สมชาย ทดสอบ", role="student")
    db_session.add(user)
    db_session.flush()
    token = service.create_session(db_session, user.user_id)
    db_session.commit()
    cookie = {"Cookie": f"modhub_session={token}"}

    response = client.get(ME, headers=cookie)
    assert response.status_code == 200
    assert response.json() == {"id": str(user.user_id), "name": "สมชาย ทดสอบ", "role": "student"}

    assert client.post("/api/auth/logout", headers=cookie).status_code == 204
    assert_problem(client.get(ME, headers=cookie), 401, "not_authenticated")


# Startup


@pytest.mark.parametrize("provider", [None, "mock"])
def test_production_refuses_the_mock_provider(monkeypatch, provider) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    if provider:
        monkeypatch.setenv("AUTH_PROVIDER", provider)

    with pytest.raises(RuntimeError, match="AUTH_PROVIDER"):
        create_app()


def test_production_starts_with_sso(monkeypatch, sso) -> None:
    monkeypatch.setenv("APP_ENV", "production")

    create_app()


@pytest.mark.parametrize("app_env", ["local", "test", "staging"])
def test_other_environments_start_with_mock(monkeypatch, app_env) -> None:
    monkeypatch.setenv("APP_ENV", app_env)

    create_app()
