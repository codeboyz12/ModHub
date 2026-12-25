"""Domain errors and the RFC 9457 problem documents they become (docs/adr/0002-error-format.md).

Every 4xx and 5xx response of the API is built by `problem_response` in this module:
- a `DomainError` a service raises: its own status, code and detail;
- invalid input: 400 `validation_error` with `invalid_params` (see app.shared.validation);
- an HTTPException that FastAPI or Starlette raise: 401 `not_authenticated`, 403 `forbidden`,
  404 `not_found` (unknown route), 405 `method_not_allowed`, each with a fixed detail and the
  exception's headers;
- any other exception: 500 `internal_error`. The stack trace goes to the log only, with the
  request id of app.shared.request_log, which this response also carries in X-Request-ID.

A `detail` or `reason` never repeats the value the user sent.
"""

import logging
from collections.abc import Mapping
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.shared.validation import to_invalid_params

PROBLEM_JSON = "application/problem+json"

logger = logging.getLogger(__name__)


class DomainError(Exception):
    """An error a service raises on purpose. The handler turns it into a problem document."""

    status: int = 500
    code: str = "internal_error"

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class NotAuthenticatedError(DomainError):
    status = 401
    code = "not_authenticated"


class ForbiddenError(DomainError):
    status = 403
    code = "forbidden"


class NotFoundError(DomainError):
    status = 404
    code = "not_found"


class NotImplementedYetError(DomainError):
    """A contract feature that is not built yet. Not Python's `NotImplementedError`."""

    status = 501
    code = "not_implemented"


class ServiceUnavailableError(DomainError):
    status = 503
    code = "service_unavailable"


def problem_response(
    request: Request,
    status: int,
    code: str,
    detail: str,
    *,
    invalid_params: list[dict[str, str]] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    """The only place that builds an error body. `detail` must never echo user input."""
    body: dict[str, object] = {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "code": code,
    }
    if invalid_params is not None:
        body["invalid_params"] = invalid_params
    return JSONResponse(body, status_code=status, media_type=PROBLEM_JSON, headers=headers)


def _validation_problem(request: Request, invalid_params: list[dict[str, str]]) -> JSONResponse:
    return problem_response(
        request,
        400,
        "validation_error",
        "One or more parameters are invalid.",
        invalid_params=invalid_params,
    )


async def _handle_domain_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)
    return problem_response(request, exc.status, exc.code, exc.detail)


async def _handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    return _validation_problem(request, to_invalid_params(exc.errors()))


_HTTP_PROBLEMS: dict[int, tuple[str, str]] = {
    401: ("not_authenticated", "Authentication is required."),
    403: ("forbidden", "You do not have permission to do this."),
    404: ("not_found", "There is nothing at this path."),
    405: ("method_not_allowed", "This path does not accept this HTTP method."),
}


async def _handle_http_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, HTTPException)
    if exc.status_code == 400:
        # FastAPI raises this itself when it cannot read the body (for example bytes that are
        # not UTF-8). Our own code raises DomainError, never HTTPException.
        return _validation_problem(
            request, [{"name": "body", "in": "body", "reason": "could not be read"}]
        )
    if exc.status_code in _HTTP_PROBLEMS:
        code, detail = _HTTP_PROBLEMS[exc.status_code]
        # A fixed detail, never exc.detail, which may hold request data. The headers stay:
        # WWW-Authenticate on 401, Allow on 405.
        return problem_response(request, exc.status_code, code, detail, headers=exc.headers)
    # No published code fits any other status, so treat it as an unexpected error.
    logger.error("unexpected HTTPException with status %s", exc.status_code)
    return _internal_error(request)


async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    # Starlette runs this handler outside every user middleware, so the request log cannot add
    # X-Request-ID to this response. It left the id in the request state for us.
    request_id = getattr(request.state, "request_id", None)
    # The trace may hold request data, so it goes to the server log and never to the client.
    # The request id matches it to the request log line.
    logger.exception("unhandled exception (request_id=%s)", request_id or "-", exc_info=exc)
    response = _internal_error(request)
    if request_id:
        response.headers["X-Request-ID"] = request_id
    return response


def _internal_error(request: Request) -> JSONResponse:
    return problem_response(request, 500, "internal_error", "An unexpected error occurred.")


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, _handle_domain_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(HTTPException, _handle_http_error)
    app.add_exception_handler(Exception, _handle_unexpected_error)
