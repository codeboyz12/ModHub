"""GET /api/health (SCRUM-14 R4)."""

from collections.abc import Iterator

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.shared.db import get_session


def test_health_is_ok_when_the_database_answers(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["db"] == "ok"
    assert isinstance(body["version"], str) and body["version"]


def test_health_is_a_503_problem_when_the_database_is_down(
    app: FastAPI, client: TestClient
) -> None:
    # Port 1 on localhost refuses connections, like a database that is down.
    unreachable = create_engine(
        "postgresql+psycopg://nobody:nothing@127.0.0.1:1/none",
        connect_args={"connect_timeout": 1},
    )

    def session_to_unreachable_database() -> Iterator[Session]:
        with Session(unreachable) as session:
            yield session

    app.dependency_overrides[get_session] = session_to_unreachable_database

    response = client.get("/api/health")

    assert response.status_code == 503
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Service Unavailable",
        "status": 503,
        "detail": "The database does not answer.",
        "instance": "/api/health",
        "code": "service_unavailable",
    }
