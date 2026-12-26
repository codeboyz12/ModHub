"""Defaults of the settings module (SCRUM-14 T4, review of #33), and the version that
GET /api/health reports (SCRUM-14 R13). On staging, Render sets RENDER_GIT_COMMIT and nobody
sets APP_VERSION (ADR 0004)."""

import pytest
from pydantic import ValidationError
from sqlalchemy.engine import make_url

from app.shared.config import Settings


@pytest.fixture(autouse=True)
def no_version_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_VERSION", raising=False)
    monkeypatch.delenv("RENDER_GIT_COMMIT", raising=False)


def test_default_database_url_uses_127_0_0_1(monkeypatch: pytest.MonkeyPatch) -> None:
    # On Windows, resolving localhost adds about 2 s to each connection.
    monkeypatch.delenv("DATABASE_URL", raising=False)
    url = make_url(Settings().database_url)
    assert (url.host, url.port) == ("127.0.0.1", 5432)


def test_version_falls_back_to_the_render_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RENDER_GIT_COMMIT", "0123456789abcdef0123456789abcdef01234567")

    assert Settings().app_version == "0123456789abcdef0123456789abcdef01234567"


def test_app_version_wins_over_the_render_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_VERSION", "abc123")
    monkeypatch.setenv("RENDER_GIT_COMMIT", "0123456789abcdef0123456789abcdef01234567")

    assert Settings().app_version == "abc123"


# The login provider (SCRUM-16 R9)


def test_default_provider_is_mock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AUTH_PROVIDER", raising=False)

    assert Settings().auth_provider == "mock"


@pytest.mark.parametrize("url", [None, "", "sso.example/login", "javascript:alert(1)"])
def test_sso_needs_a_login_url(monkeypatch: pytest.MonkeyPatch, url: str | None) -> None:
    monkeypatch.setenv("AUTH_PROVIDER", "sso")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:db-password@h/d")
    monkeypatch.delenv("SSO_LOGIN_URL", raising=False)
    if url is not None:
        monkeypatch.setenv("SSO_LOGIN_URL", url)

    with pytest.raises(ValidationError, match="SSO_LOGIN_URL") as error:
        Settings()

    # This message goes to the server log at startup. Pydantic shortens the values it shows, so
    # the password may be cut off by luck: check that it shows no values at all.
    assert "input_value" not in str(error.value)
    assert "db-password" not in str(error.value)
