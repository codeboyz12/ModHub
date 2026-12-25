"""The search parameters (SCRUM-21 R1, R8 to R11): bad input is a 400 that names the parameter,
never echoes the value, and never reaches the handler body."""

from collections.abc import Iterator
from typing import Annotated

import pytest
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient

from app.search.params import SearchParams
from app.shared.errors import install_error_handlers

THAI = "ก"
DEFAULTS = {
    "q": None,
    "dept": [],
    "day": [],
    "time": [],
    "mode": "keyword",
    "limit": 20,
    "offset": 0,
}
TOO_LONG = "must be at most 300 characters"
NOT_A_MODE = "must be one of 'keyword' or 'semantic'"
WRONG_ORDER = "the start time must be earlier than the end time"


@pytest.fixture
def calls() -> list[SearchParams]:
    """The parameters of every request that reached the handler."""
    return []


@pytest.fixture
def client(calls: list[SearchParams]) -> Iterator[TestClient]:
    """A small app of its own: the real endpoint belongs to T4."""
    app = FastAPI()
    install_error_handlers(app)

    @app.get("/search")
    def search(params: Annotated[SearchParams, Query()]) -> SearchParams:
        calls.append(params)
        return params

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def accepted(client, calls):
    """Send a good request; return the parameters the handler got."""

    def send(params) -> dict:
        response = client.get("/search", params=params)
        assert response.status_code == 200, response.text
        assert len(calls) == 1
        return response.json()

    return send


@pytest.fixture
def rejected(client, calls, assert_problem):
    """Send a bad request; check the 400 problem and that no handler ran. Return invalid_params."""

    def send(params) -> list[dict]:
        body = assert_problem(client.get("/search", params=params), 400, "validation_error")
        assert calls == [], "the handler body ran on invalid input"
        return body["invalid_params"]

    return send


def invalid(name: str, reason: str) -> dict[str, str]:
    return {"name": name, "in": "query", "reason": reason}


# R1: the parameters and their defaults


def test_no_parameters_gives_the_defaults(accepted) -> None:
    assert accepted({}) == DEFAULTS


def test_every_parameter_is_accepted(accepted) -> None:
    sent = {
        "q": "แคลคูลัส",
        "dept": ["MTH", "CPE"],
        "day": [1, 3],
        "time": ["08:30-12:30", "12:30-16:30"],
        "mode": "semantic",
        "limit": 10,
        "offset": 30,
    }

    assert accepted(sent) == sent


def test_unknown_parameter_is_ignored(accepted) -> None:
    assert accepted({"colour": "red", "day": 1}) == DEFAULTS | {"day": [1]}


# R8: q


@pytest.mark.parametrize("char", ["a", THAI])
def test_q_of_300_characters_is_accepted(accepted, char) -> None:
    assert accepted({"q": char * 300})["q"] == char * 300


@pytest.mark.parametrize("char", ["a", THAI])
def test_q_of_301_characters_is_rejected(rejected, char) -> None:
    assert rejected({"q": char * 301}) == [invalid("q", TOO_LONG)]


@pytest.mark.parametrize("q", ["a" * 300 + " ", " " + THAI * 300, " " * 301])
def test_q_is_counted_before_the_spaces_are_removed(rejected, q) -> None:
    assert rejected({"q": q}) == [invalid("q", TOO_LONG)]


@pytest.mark.parametrize(
    ("sent", "expected"),
    [("  คณิต  สมชาย ", "คณิต  สมชาย"), ("", None), ("   ", None), (" " * 300, None)],
)
def test_spaces_around_q_are_removed_and_empty_is_none(accepted, sent, expected) -> None:
    assert accepted({"q": sent})["q"] == expected


def test_q_with_nul_is_rejected(rejected) -> None:
    assert rejected({"q": "a\x00b"}) == [invalid("q", "must not contain the NUL character")]


# dept: an unknown code is not an error (R3), only text that cannot be a code is


@pytest.mark.parametrize("dept", ["NO-SUCH-DEPT", "", "a" * 32, THAI * 32])
def test_any_dept_up_to_32_characters_is_accepted(accepted, dept) -> None:
    assert accepted({"dept": dept})["dept"] == [dept]


@pytest.mark.parametrize(
    ("bad", "reason"),
    [
        ("a" * 33, "must be at most 32 characters"),
        (THAI * 33, "must be at most 32 characters"),
        ("M\x00", "must not contain the NUL character"),
    ],
)
def test_bad_dept_among_good_ones_is_rejected(rejected, bad, reason) -> None:
    assert rejected({"dept": ["MTH", bad]}) == [invalid("dept", reason)]


# R9: day


def test_first_and_last_day_are_accepted(accepted) -> None:
    assert accepted({"day": [1, 7]})["day"] == [1, 7]


@pytest.mark.parametrize(
    ("bad", "reason"),
    [
        ("0", "must be at least 1"),
        ("8", "must be at most 7"),
        ("monday", "must be an integer"),
        ("1.5", "must be an integer"),
        ("", "must be an integer"),
    ],
)
@pytest.mark.parametrize("others", [[], ["1", "7"]], ids=["alone", "among good ones"])
def test_bad_day_is_rejected(rejected, others, bad, reason) -> None:
    assert rejected({"day": [*others, bad]}) == [invalid("day", reason)]


# R10: time


@pytest.mark.parametrize("time", ["00:00-23:59", "09:00-09:01"])
def test_good_time_is_accepted(accepted, time) -> None:
    assert accepted({"time": time})["time"] == [time]


@pytest.mark.parametrize(
    ("bad", "reason"),
    [
        ("9:00-12:00", "has the wrong format"),
        ("09:00-24:00", "has the wrong format"),
        ("09:60-12:00", "has the wrong format"),
        ("09:00", "has the wrong format"),
        ("", "has the wrong format"),
        ("09:00-09:00", WRONG_ORDER),
        ("12:00-09:00", WRONG_ORDER),
    ],
)
@pytest.mark.parametrize("others", [[], ["08:30-12:30"]], ids=["alone", "among good ones"])
def test_bad_time_is_rejected(rejected, others, bad, reason) -> None:
    assert rejected({"time": [*others, bad]}) == [invalid("time", reason)]


# Q5: a value sent twice counts once


@pytest.mark.parametrize(
    ("name", "sent", "expected"),
    [
        ("dept", ["MTH", "CPE", "MTH"], ["MTH", "CPE"]),
        ("day", ["3", "1", "3", "03"], [3, 1]),
        (
            "time",
            ["12:30-16:30", "08:30-12:30", "12:30-16:30"],
            ["12:30-16:30", "08:30-12:30"],
        ),
    ],
)
def test_repeated_value_counts_once_in_the_order_sent(accepted, name, sent, expected) -> None:
    assert accepted({name: sent})[name] == expected


# R11: mode


@pytest.mark.parametrize("mode", ["keyword", "semantic"])
def test_known_mode_is_accepted(accepted, mode) -> None:
    assert accepted({"mode": mode})["mode"] == mode


@pytest.mark.parametrize("mode", ["hybrid", "KEYWORD", ""])
def test_unknown_mode_is_rejected(rejected, mode) -> None:
    assert rejected({"mode": mode}) == [invalid("mode", NOT_A_MODE)]


# Paging


@pytest.mark.parametrize(("name", "value"), [("limit", 1), ("limit", 50), ("offset", 0)])
def test_paging_limits_are_accepted(accepted, name, value) -> None:
    assert accepted({name: value})[name] == value


@pytest.mark.parametrize(
    ("name", "value", "reason"),
    [
        ("limit", 0, "must be at least 1"),
        ("limit", 51, "must be at most 50"),
        ("offset", -1, "must be at least 0"),
    ],
)
def test_paging_outside_the_limits_is_rejected(rejected, name, value, reason) -> None:
    assert rejected({name: value}) == [invalid(name, reason)]


# Every bad parameter is named, and no value comes back


def test_every_bad_parameter_is_named_and_no_value_is_echoed(client, calls, assert_problem) -> None:
    bad = {
        "q": "สมหญิงใจดี" * 31,
        "dept": "ภาควิชาลับ" * 4,
        "day": "98765",
        "time": "13:37-12:34",
        "mode": "โหมดลับ",
    }

    response = client.get("/search", params=bad)

    body = assert_problem(response, 400, "validation_error")
    assert [param["name"] for param in body["invalid_params"]] == list(bad)
    assert calls == []
    # Look in the parsed values too: JSON may write Thai as escapes.
    for text in (response.text, str(body)):
        for value in ("สมหญิงใจดี", "ภาควิชาลับ", "98765", "13:37", "12:34", "โหมดลับ"):
            assert value not in text
