"""The shared validation helper (SCRUM-14 R10): bad input is a 400 that names the field,
never echoes the value, and never reaches the handler body."""

from collections.abc import Iterator
from typing import Annotated

import pytest
from fastapi import APIRouter, FastAPI, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field

from app.shared.validation import (
    DEFAULT_LIMIT,
    DEFAULT_OFFSET,
    ClockTime,
    DayOfWeek,
    Limit,
    NoNul,
    Offset,
    SearchText,
    TimeWindow,
)

NAME = "สมหญิงใจดี"  # a person's name in a search text: must never come back in an error
BIGINT_MAX = 2**63 - 1
EXTRA = "ข้อมูลส่วนตัว"  # a key the user made up: must never come back in an error
NOT_ALLOWED = "has a field that is not allowed"


class SearchParams(BaseModel):
    q: SearchText | None = None
    day: list[DayOfWeek] = []
    time: TimeWindow | None = None
    limit: Limit = DEFAULT_LIMIT
    offset: Offset = DEFAULT_OFFSET


class NewItem(BaseModel):
    title: str
    count: int = Field(ge=1)


class ClockParams(BaseModel):
    at: ClockTime


class Line(BaseModel):
    x: int


class Order(BaseModel):
    items: list[Line]


class Account(BaseModel):
    """Another field that reuses the NUL check."""

    account_id: Annotated[str, NoNul]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class StrictLine(Strict):
    x: int


class StrictOrder(Strict):
    line: StrictLine
    lines: list[StrictLine] = []


class StrictParams(Strict):
    page: int = 1


@pytest.fixture
def calls() -> list[str]:
    """Names of the test handlers whose body ran."""
    return []


@pytest.fixture
def client(app: FastAPI, calls: list[str]) -> Iterator[TestClient]:
    router = APIRouter()

    @router.get("/search")
    def search(params: Annotated[SearchParams, Query()]) -> SearchParams:
        calls.append("search")
        return params

    @router.get("/items/{item_id}")
    def get_item(item_id: int) -> dict[str, int]:
        calls.append("get_item")
        return {"item_id": item_id}

    @router.post("/items")
    def create_item(item: NewItem) -> NewItem:
        calls.append("create_item")
        return item

    @router.get("/clock")
    def clock(params: Annotated[ClockParams, Query()]) -> ClockParams:
        calls.append("clock")
        return params

    @router.post("/orders")
    def create_order(order: Order) -> Order:
        calls.append("create_order")
        return order

    @router.post("/accounts")
    def create_account(account: Account) -> Account:
        calls.append("create_account")
        return account

    @router.post("/strict-orders")
    def create_strict_order(order: StrictOrder) -> StrictOrder:
        calls.append("create_strict_order")
        return order

    @router.get("/strict-search")
    def strict_search(params: Annotated[StrictParams, Query()]) -> StrictParams:
        calls.append("strict_search")
        return params

    app.include_router(router, prefix="/api/test")
    with TestClient(app) as test_client:
        yield test_client


def invalid(client, assert_problem, calls, method: str, url: str, **kwargs) -> list[dict]:
    """Send a bad request; check the 400 problem and that no handler ran. Return invalid_params."""
    response = client.request(method, url, **kwargs)
    body = assert_problem(response, 400, "validation_error")
    assert body["detail"] == "One or more parameters are invalid."
    assert calls == [], "the handler body ran on invalid input"
    return body["invalid_params"]


@pytest.mark.parametrize(
    ("query", "name", "reason"),
    [
        ("day=9", "day", "must be at most 7"),
        ("day=0", "day", "must be at least 1"),
        ("day=monday", "day", "must be an integer"),
        ("limit=0", "limit", "must be at least 1"),
        ("limit=51", "limit", "must be at most 50"),
        ("offset=-1", "offset", "must be at least 0"),
        (f"offset={BIGINT_MAX + 1}", "offset", f"must be at most {BIGINT_MAX}"),
        ("q=abc%00def", "q", "must not contain the NUL character"),
        ("time=9:00-12:00", "time", "has the wrong format"),
        ("time=09:00-24:00", "time", "has the wrong format"),
        ("time=12:00-09:00", "time", "the start time must be earlier than the end time"),
        ("time=09:00-09:00", "time", "the start time must be earlier than the end time"),
        (f"q={NAME * 31}", "q", "must be at most 300 characters"),
    ],
)
def test_bad_query_parameter_is_named(client, assert_problem, calls, query, name, reason) -> None:
    params = invalid(client, assert_problem, calls, "GET", f"/api/test/search?{query}")

    assert params == [{"name": name, "in": "query", "reason": reason}]


def test_the_rejected_value_is_never_echoed(client, assert_problem, calls) -> None:
    response = client.get("/api/test/search", params={"q": NAME * 31, "time": "13:37-12:34"})

    assert_problem(response, 400, "validation_error")
    assert NAME not in response.text
    assert "13:37" not in response.text
    assert calls == []


def test_one_entry_per_bad_field(client, assert_problem, calls) -> None:
    params = invalid(client, assert_problem, calls, "GET", "/api/test/search?limit=0&offset=-1")

    assert {(p["name"], p["in"]) for p in params} == {("limit", "query"), ("offset", "query")}
    assert len(params) == 2


@pytest.mark.parametrize("query", ["day=1&day=9", "day=8&day=9"])
def test_list_parameter_is_one_entry_without_positions(
    client, assert_problem, calls, query
) -> None:
    params = invalid(client, assert_problem, calls, "GET", f"/api/test/search?{query}")

    assert params == [{"name": "day", "in": "query", "reason": "must be at most 7"}]


@pytest.mark.parametrize("at", ["09:00", "23:59"])
def test_clock_time_accepts_hh_mm(client, calls, at) -> None:
    response = client.get("/api/test/clock", params={"at": at})

    assert response.status_code == 200
    assert response.json() == {"at": at}
    assert calls == ["clock"]


@pytest.mark.parametrize("at", ["24:00", "9:00", "09:60"])
def test_clock_time_rejects_other_formats(client, assert_problem, calls, at) -> None:
    params = invalid(client, assert_problem, calls, "GET", f"/api/test/clock?at={at}")

    assert params == [{"name": "at", "in": "query", "reason": "has the wrong format"}]


def test_nested_body_field_is_named_without_positions(client, assert_problem, calls) -> None:
    params = invalid(
        client, assert_problem, calls, "POST", "/api/test/orders", json={"items": [{"x": "a"}]}
    )

    # Pydantic reports loc ("body", "items", 0, "x").
    assert params == [{"name": "items.x", "in": "body", "reason": "must be an integer"}]


def test_bad_path_parameter_is_named(client, assert_problem, calls) -> None:
    params = invalid(client, assert_problem, calls, "GET", "/api/test/items/abc")

    assert params == [{"name": "item_id", "in": "path", "reason": "must be an integer"}]


def test_bad_body_field_is_named(client, assert_problem, calls) -> None:
    params = invalid(client, assert_problem, calls, "POST", "/api/test/items", json={"count": 0})

    assert params == [
        {"name": "title", "in": "body", "reason": "is required"},
        {"name": "count", "in": "body", "reason": "must be at least 1"},
    ]


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        pytest.param(b'{"title":', "is not valid JSON", id="broken JSON"),
        pytest.param(None, "is required", id="no body"),
        pytest.param(b'{"title": "\xff\xfe", "count": 1}', "could not be read", id="not UTF-8"),
    ],
)
def test_unreadable_body_is_a_400_named_body(
    client, assert_problem, calls, content, reason
) -> None:
    params = invalid(
        client,
        assert_problem,
        calls,
        "POST",
        "/api/test/items",
        content=content,
        headers={"content-type": "application/json"},
    )

    assert params == [{"name": "body", "in": "body", "reason": reason}]


def test_valid_parameters_reach_the_handler_with_defaults(client, calls) -> None:
    response = client.get(
        "/api/test/search", params={"q": NAME * 30, "day": [1, 7], "time": "09:00-12:00"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "q": NAME * 30,
        "day": [1, 7],
        "time": "09:00-12:00",
        "limit": 20,
        "offset": 0,
    }
    assert calls == ["search"]


def test_largest_bigint_offset_is_accepted(client, calls) -> None:
    response = client.get("/api/test/search", params={"offset": BIGINT_MAX})

    assert response.status_code == 200
    assert response.json()["offset"] == BIGINT_MAX
    assert calls == ["search"]


def test_nul_check_guards_other_fields(client, assert_problem, calls) -> None:
    params = invalid(
        client, assert_problem, calls, "POST", "/api/test/accounts", json={"account_id": "a\x00b"}
    )

    assert params == [
        {"name": "account_id", "in": "body", "reason": "must not contain the NUL character"}
    ]


def test_nul_check_accepts_text_without_nul(client, calls) -> None:
    response = client.post("/api/test/accounts", json={"account_id": NAME})

    assert response.status_code == 200
    assert calls == ["create_account"]


@pytest.mark.parametrize(
    ("method", "url", "kwargs", "name", "where"),
    [
        pytest.param(
            "POST",
            "/api/test/strict-orders",
            {"json": {"line": {"x": 1}, EXTRA: 1}},
            "body",
            "body",
            id="top level",
        ),
        pytest.param(
            "POST",
            "/api/test/strict-orders",
            {"json": {"line": {"x": 1, EXTRA: 1}}},
            "line",
            "body",
            id="nested object",
        ),
        pytest.param(
            "POST",
            "/api/test/strict-orders",
            {"json": {"line": {"x": 1}, "lines": [{"x": 1}, {"x": 2, EXTRA: 1}]}},
            "lines",
            "body",
            id="in a list",
        ),
        pytest.param(
            "GET",
            "/api/test/strict-search",
            {"params": {"page": 1, EXTRA: 1}},
            "query",
            "query",
            id="query",
        ),
    ],
)
def test_extra_field_is_named_by_its_parent_not_its_key(
    client, assert_problem, calls, method, url, kwargs, name, where
) -> None:
    response = client.request(method, url, **kwargs)

    body = assert_problem(response, 400, "validation_error")
    assert calls == []
    assert body["invalid_params"] == [{"name": name, "in": where, "reason": NOT_ALLOWED}]
    assert EXTRA not in response.text
