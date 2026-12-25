"""One structured JSON log line per HTTP request (SCRUM-14 R11, design.md §6).

Fields: time, level, method, path (no query string), route (the matched path template, or null),
status (null when the request was cancelled before a response started), duration_ms, request_id.
Never logged: query strings, headers, cookies, bodies, user ids.

The request id is made here for every request; a client's X-Request-ID is ignored. It goes into
the X-Request-ID response header and into scope["state"], where the 500 handler in
app.shared.errors reads it: that handler runs outside this middleware.
"""

import json
import logging
import sys
import time
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import FastAPI
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

LOGGER_NAME = "app.request"
HANDLER_NAME = "modhub-request-log"

logger = logging.getLogger(LOGGER_NAME)


class JsonFormatter(logging.Formatter):
    """One JSON object per line. ASCII only, so no line is lost on a non-UTF-8 stdout."""

    def format(self, record: logging.LogRecord) -> str:
        line = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            **getattr(record, "request", {}),
        }
        return json.dumps(line, ensure_ascii=True)


class RequestLogMiddleware:
    """Pure ASGI middleware. It must be the outermost user middleware."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        status: int | None = None
        started = time.perf_counter()

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception:
            status = 500
            raise
        finally:
            # A cancelled request (CancelledError is not an Exception) keeps status None
            # when no response had started.
            route = scope.get("route")
            request: dict[str, Any] = {
                "method": scope["method"],
                "path": scope["path"],
                "route": getattr(route, "path", None),
                "status": status,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                "request_id": request_id,
            }
            logger.info("request", extra={"request": request})


class _DropAll(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return False


def install_request_log(app: FastAPI, log_level: str) -> None:
    """Log every request of `app` at INFO to stdout and silence uvicorn's access log.

    Safe to call for several apps in one process: the logger keeps a single handler.
    An unknown `log_level` raises ValueError, so a bad LOG_LEVEL stops the app at startup.
    """
    logger.setLevel(log_level.upper())
    logger.propagate = False
    for old in [h for h in logger.handlers if h.name == HANDLER_NAME]:
        logger.removeHandler(old)
    handler = logging.StreamHandler(sys.stdout)
    handler.name = HANDLER_NAME
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)

    # uvicorn's access log prints the query string. A filter, unlike `disabled`, survives
    # uvicorn configuring logging again after the app is created.
    access = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, _DropAll) for f in access.filters):
        access.addFilter(_DropAll())

    app.add_middleware(RequestLogMiddleware)
