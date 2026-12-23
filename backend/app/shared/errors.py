"""Domain errors and the RFC 9457 problem documents they become (docs/adr/0002-error-format.md).

SCRUM-14 T4 adds the base class and the 503 that /health needs. T6 adds the other errors and
the handlers for validation errors, unknown routes and unhandled exceptions.
"""

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

PROBLEM_JSON = "application/problem+json"


class DomainError(Exception):
    """An error a service raises on purpose. The handler turns it into a problem document."""

    status: int = 500
    code: str = "internal_error"

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class ServiceUnavailableError(DomainError):
    status = 503
    code = "service_unavailable"


def problem_response(request: Request, status: int, code: str, detail: str) -> JSONResponse:
    """The only place that builds an error body. `detail` must never echo user input."""
    body = {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "code": code,
    }
    return JSONResponse(body, status_code=status, media_type=PROBLEM_JSON)


async def _handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
    return problem_response(request, exc.status, exc.code, exc.detail)


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, _handle_domain_error)
