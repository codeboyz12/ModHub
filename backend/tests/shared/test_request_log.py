"""One structured log line per request (SCRUM-14 R11, design.md §6)."""

import asyncio
import json
import logging
import logging.config
from collections.abc import Callable, Iterator
from typing import Any

import pytest
import uvicorn.config
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient

from app.main import create_app
from app.shared.config import get_settings
from app.shared.errors import install_error_handlers
from app.shared.request_log import RequestLogMiddleware

SECRET = "Somchai-6501234567"  # stands for a person's name in a search query
FIELDS = {"time", "level", "method", "path", "route", "status", "duration_ms", "request_id"}


def _add_test_routes(app: FastAPI) -> None:
    # Mounted like a real feature router: its own prefix, then /api.
    router = APIRouter(prefix="/test")

    @router.get("/items/{item_id}")
    def get_item(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    @router.get("/crash")
    def crash() -> None:
        raise RuntimeError(f"database row for {SECRET}")

    app.include_router(router, prefix="/api")


@pytest.fixture(autouse=True)
def _fresh_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def make_client(capsys: pytest.CaptureFixture[str]) -> Callable[..., TestClient]:
    """Build the app inside the test, so its log handler writes to the stdout capsys reads."""

    def make(raise_server_exceptions: bool = True) -> TestClient:
        app = create_app()
        _add_test_routes(app)
        return TestClient(app, raise_server_exceptions=raise_server_exceptions)

    return make


@pytest.fixture
def log_lines(capsys: pytest.CaptureFixture[str]) -> Callable[[], list[dict[str, Any]]]:
    def read() -> list[dict[str, Any]]:
        out = capsys.readouterr().out
        return [json.loads(line) for line in out.splitlines() if line.strip()]

    return read


def _one_line(log_lines: Callable[[], list[dict[str, Any]]]) -> dict[str, Any]:
    lines = log_lines()
    assert len(lines) == 1, lines
    return lines[0]


def test_200_logs_one_line_with_exactly_the_allowed_fields(make_client, log_lines) -> None:
    response = make_client().get("/api/test/items/7")

    assert response.status_code == 200
    line = _one_line(log_lines)
    assert set(line) == FIELDS
    assert line["level"] == "INFO"
    assert line["method"] == "GET"
    assert line["path"] == "/api/test/items/7"
    assert line["route"] == "/test/items/{item_id}"
    assert line["status"] == 200
    assert isinstance(line["duration_ms"], int | float) and line["duration_ms"] >= 0
    assert line["request_id"] == response.headers["X-Request-ID"]


def test_400_is_logged(make_client, log_lines) -> None:
    response = make_client().get("/api/test/items/abc")

    assert response.status_code == 400
    line = _one_line(log_lines)
    assert (line["status"], line["route"]) == (400, "/test/items/{item_id}")


def test_404_is_logged_with_null_route(make_client, log_lines) -> None:
    response = make_client().get("/api/no-such-path")

    assert response.status_code == 404
    line = _one_line(log_lines)
    assert (line["status"], line["route"], line["path"]) == (404, None, "/api/no-such-path")


def test_405_is_logged_with_the_route(make_client, log_lines) -> None:
    response = make_client().post("/api/health")

    assert response.status_code == 405
    line = _one_line(log_lines)
    assert (line["status"], line["route"]) == (405, "/health")


def test_unhandled_exception_is_logged_as_500_and_raised(make_client, log_lines) -> None:
    with pytest.raises(RuntimeError):
        make_client(raise_server_exceptions=True).get("/api/test/crash")

    line = _one_line(log_lines)
    assert (line["status"], line["route"]) == (500, "/test/crash")


def test_500_response_carries_the_logged_request_id(make_client, log_lines, caplog) -> None:
    with caplog.at_level(logging.ERROR, logger="app.shared.errors"):
        response = make_client(raise_server_exceptions=False).get("/api/test/crash")

    assert response.status_code == 500
    line = _one_line(log_lines)
    assert line["status"] == 500
    assert response.headers["X-Request-ID"] == line["request_id"]
    # The stack trace line can be matched to the request line.
    messages = [r.getMessage() for r in caplog.records if r.name == "app.shared.errors"]
    assert messages == [f"unhandled exception (request_id={line['request_id']})"]


def test_500_without_the_middleware_still_answers(caplog, assert_problem) -> None:
    app = FastAPI()
    install_error_handlers(app)

    @app.get("/api/crash")
    def crash() -> None:
        raise RuntimeError("boom")

    with caplog.at_level(logging.ERROR, logger="app.shared.errors"):
        response = TestClient(app, raise_server_exceptions=False).get("/api/crash")

    assert_problem(response, 500, "internal_error")
    assert "X-Request-ID" not in response.headers
    messages = [r.getMessage() for r in caplog.records if r.name == "app.shared.errors"]
    assert messages == ["unhandled exception (request_id=-)"]


def test_request_id_is_made_by_the_server(make_client, log_lines) -> None:
    client = make_client()
    first = client.get("/api/test/items/1", headers={"X-Request-ID": "client-value"})
    second = client.get("/api/test/items/2")

    lines = log_lines()
    ids = [line["request_id"] for line in lines]
    assert "client-value" not in ids
    assert first.headers["X-Request-ID"] != "client-value"
    assert len(first.headers.get_list("X-Request-ID")) == 1
    assert ids == [first.headers["X-Request-ID"], second.headers["X-Request-ID"]]
    assert ids[0] != ids[1]


def test_query_headers_cookies_and_body_are_not_logged(
    make_client, capsys: pytest.CaptureFixture[str]
) -> None:
    client = make_client()
    client.cookies.set("modhub_session", SECRET)
    client.get(f"/api/test/items/1?q={SECRET}", headers={"Authorization": f"Bearer {SECRET}"})
    client.post(f"/api/health?q={SECRET}", content=SECRET.encode())

    out = capsys.readouterr().out
    assert SECRET not in out
    lines = [json.loads(line) for line in out.splitlines()]
    assert len(lines) == 2
    assert all("?" not in line["path"] for line in lines)


def test_thai_path_is_logged_as_ascii_and_round_trips(
    make_client, capsys: pytest.CaptureFixture[str]
) -> None:
    make_client().get("/api/วิชา")

    out = capsys.readouterr().out.strip()
    assert out.isascii()
    assert json.loads(out)["path"] == "/api/วิชา"


@pytest.mark.parametrize("level", ["INFO", "info"])
def test_log_level_info_writes_lines(monkeypatch, make_client, log_lines, level) -> None:
    monkeypatch.setenv("LOG_LEVEL", level)
    get_settings.cache_clear()

    make_client().get("/api/test/items/1")

    assert len(log_lines()) == 1


def test_log_level_warning_hides_request_lines(monkeypatch, make_client, log_lines) -> None:
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    get_settings.cache_clear()

    make_client().get("/api/test/items/1")

    assert log_lines() == []


def test_unknown_log_level_fails_at_startup(monkeypatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "nonsense")
    get_settings.cache_clear()

    with pytest.raises(ValueError):
        create_app()


def test_creating_the_app_twice_does_not_duplicate_lines(make_client, log_lines) -> None:
    make_client()
    make_client().get("/api/test/items/1")

    assert len(log_lines()) == 1


def test_cancelled_request_is_logged_with_null_status(capsys) -> None:
    create_app()  # installs the handler on the stdout capsys reads

    async def cancelled_app(scope, receive, send) -> None:
        raise asyncio.CancelledError

    async def receive() -> dict[str, Any]:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict[str, Any]) -> None:
        raise AssertionError("nothing may be sent")

    scope = {"type": "http", "method": "GET", "path": "/api/slow", "headers": []}
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(RequestLogMiddleware(cancelled_app)(scope, receive, send))

    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert len(lines) == 1
    assert (lines[0]["status"], lines[0]["path"], lines[0]["route"]) == (None, "/api/slow", None)


class _Collect(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


@pytest.fixture
def restore_uvicorn_loggers() -> Iterator[None]:
    names = ["uvicorn", "uvicorn.error", "uvicorn.access"]
    saved = {}
    for name in names:
        logger = logging.getLogger(name)
        saved[name] = (logger.level, logger.handlers[:], logger.filters[:], logger.propagate)
    yield
    for name, (level, handlers, filters, propagate) in saved.items():
        logger = logging.getLogger(name)
        logger.setLevel(level)
        logger.handlers[:] = handlers
        logger.filters[:] = filters
        logger.propagate = propagate
        logger.disabled = False


def test_uvicorn_access_log_stays_off_after_uvicorn_configures_logging(
    restore_uvicorn_loggers,
) -> None:
    create_app()
    # uvicorn configures logging before it imports the app, but a server built from an app
    # object configures it afterwards. Either way the access log must stay silent.
    logging.config.dictConfig(uvicorn.config.LOGGING_CONFIG)
    access = logging.getLogger("uvicorn.access")
    collect = _Collect()
    access.addHandler(collect)

    access.info('%s - "%s %s HTTP/%s" %d', "1.2.3.4", "GET", f"/api/x?q={SECRET}", "1.1", 200)

    assert collect.records == []
