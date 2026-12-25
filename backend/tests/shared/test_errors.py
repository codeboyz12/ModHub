"""Every error is an RFC 9457 problem document (SCRUM-14 R9, docs/adr/0002-error-format.md)."""

import logging
from collections.abc import Iterator

import pytest
from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.shared.errors import (
    DomainError,
    ForbiddenError,
    NotAuthenticatedError,
    NotFoundError,
    NotImplementedYetError,
    ServiceUnavailableError,
)

SECRET = "สมชาย-6501234567"  # stands for data a stack trace could carry

DOMAIN_ERRORS: list[tuple[type[DomainError], int, str]] = [
    (NotAuthenticatedError, 401, "not_authenticated"),
    (ForbiddenError, 403, "forbidden"),
    (NotFoundError, 404, "not_found"),
    (NotImplementedYetError, 501, "not_implemented"),
    (ServiceUnavailableError, 503, "service_unavailable"),
]


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    """The real app plus test-only routes that raise errors."""
    router = APIRouter()

    @router.get("/raise/{name}")
    def raise_domain_error(name: str) -> None:
        error = {cls.__name__: cls for cls, _, _ in DOMAIN_ERRORS}[name]
        raise error(f"Detail of {name}.")

    @router.get("/http/{status}")
    def raise_http_error(status: int) -> None:
        # As FastAPI's security classes do: a status, a detail and maybe a header.
        raise HTTPException(
            status_code=status, detail=SECRET, headers={"WWW-Authenticate": "Bearer"}
        )

    @router.get("/teapot")
    def teapot() -> None:
        raise HTTPException(status_code=418, detail=SECRET)

    @router.get("/crash")
    def crash() -> None:
        raise RuntimeError(f"database row for {SECRET}")

    app.include_router(router, prefix="/api/test")
    # Return the 500 response instead of re-raising, as a real server does.
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.mark.parametrize(("error", "status", "code"), DOMAIN_ERRORS)
def test_domain_error_becomes_its_problem(client, assert_problem, error, status, code) -> None:
    response = client.get(f"/api/test/raise/{error.__name__}")

    body = assert_problem(response, status, code)
    assert body["detail"] == f"Detail of {error.__name__}."
    assert "invalid_params" not in body


def test_unknown_path_is_a_404_not_found(client, assert_problem) -> None:
    response = client.get("/api/no-such-path")

    body = assert_problem(response, 404, "not_found")
    assert body["title"] == "Not Found"


def test_wrong_method_is_a_405_method_not_allowed(client, assert_problem) -> None:
    response = client.post("/api/health")

    body = assert_problem(response, 405, "method_not_allowed")
    assert body["title"] == "Method Not Allowed"
    assert response.headers["allow"] == "GET"


@pytest.mark.parametrize(
    ("status", "code", "detail"),
    [
        (401, "not_authenticated", "Authentication is required."),
        (403, "forbidden", "You do not have permission to do this."),
    ],
)
def test_http_exception_401_403_get_their_codes(
    client, assert_problem, status, code, detail
) -> None:
    response = client.get(f"/api/test/http/{status}")

    body = assert_problem(response, status, code)
    # A fixed detail: the exception's own detail may hold request data.
    assert body["detail"] == detail
    assert SECRET not in response.text
    assert response.headers["www-authenticate"] == "Bearer"


def test_http_exception_with_another_status_is_a_generic_500(
    client, assert_problem, caplog
) -> None:
    with caplog.at_level(logging.ERROR, logger="app.shared.errors"):
        response = client.get("/api/test/teapot")

    body = assert_problem(response, 500, "internal_error")
    assert body["detail"] == "An unexpected error occurred."
    assert SECRET not in response.text
    # Logged with its status; its detail may hold request data, so it stays out of the log.
    errors = [record for record in caplog.records if record.levelno >= logging.ERROR]
    assert any("418" in record.getMessage() for record in errors)
    assert SECRET not in caplog.text


def test_unhandled_exception_is_a_generic_500(client, assert_problem, caplog) -> None:
    with caplog.at_level(logging.ERROR, logger="app.shared.errors"):
        response = client.get("/api/test/crash")

    body = assert_problem(response, 500, "internal_error")
    assert body["detail"] == "An unexpected error occurred."
    assert SECRET not in response.text
    assert "Traceback" not in response.text
    # The trace goes to the server log instead.
    logged = [record.exc_info[1] for record in caplog.records if record.exc_info]
    assert any(SECRET in str(exc) for exc in logged)
