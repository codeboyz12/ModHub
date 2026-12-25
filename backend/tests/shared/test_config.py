"""The version that GET /api/health reports (SCRUM-14 R13). On staging, Render sets
RENDER_GIT_COMMIT and nobody sets APP_VERSION (ADR 0004)."""

import pytest

from app.shared.config import Settings


@pytest.fixture(autouse=True)
def no_version_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_VERSION", raising=False)
    monkeypatch.delenv("RENDER_GIT_COMMIT", raising=False)


def test_version_falls_back_to_the_render_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RENDER_GIT_COMMIT", "0123456789abcdef0123456789abcdef01234567")

    assert Settings().app_version == "0123456789abcdef0123456789abcdef01234567"


def test_app_version_wins_over_the_render_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_VERSION", "abc123")
    monkeypatch.setenv("RENDER_GIT_COMMIT", "0123456789abcdef0123456789abcdef01234567")

    assert Settings().app_version == "abc123"
