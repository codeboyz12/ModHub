"""Defaults of the settings module (SCRUM-14 T4, review of #33)."""

import pytest
from sqlalchemy.engine import make_url

from app.shared.config import Settings


def test_default_database_url_uses_127_0_0_1(monkeypatch: pytest.MonkeyPatch) -> None:
    # On Windows, resolving localhost adds about 2 s to each connection.
    monkeypatch.delenv("DATABASE_URL", raising=False)
    url = make_url(Settings().database_url)
    assert (url.host, url.port) == ("127.0.0.1", 5432)
