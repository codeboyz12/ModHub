"""The API contract docs/api/openapi.yaml (SCRUM-14 R2)."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi.routing import APIRoute
from openapi_spec_validator import validate

from app.main import API_PREFIX, create_app

CONTRACT = Path(__file__).resolve().parents[3] / "docs" / "api" / "openapi.yaml"
HTTP_METHODS = {"get", "put", "post", "delete", "patch", "options", "head", "trace"}

# Every Sprint 1 endpoint (SCRUM-14 design §3). Later sprints extend this set.
SPRINT1_OPERATIONS = {
    ("get", "/health"),
    ("get", "/auth/login"),
    ("get", "/auth/mock/accounts"),
    ("post", "/auth/mock/login"),
    ("post", "/auth/logout"),
    ("get", "/auth/me"),
    ("get", "/instructor/ping"),
    ("get", "/courses/search"),
    ("get", "/courses/departments"),
    ("get", "/courses/{course_id}"),
}


@pytest.fixture(scope="module")
def spec() -> dict[str, Any]:
    loaded = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict), f"{CONTRACT} is empty or not a YAML mapping"
    return loaded


def operations(spec: dict[str, Any]) -> Iterator[tuple[str, str, dict[str, Any]]]:
    for path, item in spec.get("paths", {}).items():
        for method, operation in item.items():
            if method in HTTP_METHODS:
                yield method, path, operation


def test_spec_is_valid_openapi_3_1(spec: dict[str, Any]) -> None:
    assert str(spec["openapi"]).startswith("3.1")
    validate(spec)


def test_every_operation_has_success_and_problem_errors(spec: dict[str, Any]) -> None:
    problems = []
    for method, path, operation in operations(spec):
        where = f"{method.upper()} {path}"
        responses = operation.get("responses", {})
        if "x-roles" not in operation:
            problems.append(f"{where}: no x-roles")
        if not any(code.startswith(("2", "3")) for code in responses):
            problems.append(f"{where}: no success response")
        if "500" not in responses:
            problems.append(f"{where}: no 500 response")
        for code, response in responses.items():
            if not code.startswith(("4", "5")):
                continue
            ref = response.get("$ref", "")
            if not ref.startswith("#/components/responses/"):
                problems.append(f"{where} {code}: not a shared problem response")
                continue
            shared = spec["components"]["responses"][ref.rsplit("/", 1)[1]]
            if "application/problem+json" not in shared.get("content", {}):
                problems.append(f"{where} {code}: {ref} is not application/problem+json")
    assert not problems, "\n".join(problems)


def test_every_sprint1_operation_is_specified(spec: dict[str, Any]) -> None:
    specified = {(method, path) for method, path, _ in operations(spec)}
    missing = sorted(SPRINT1_OPERATIONS - specified)
    assert not missing, f"Sprint 1 operations missing from the contract: {missing}"


def test_course_search_session_is_optional(spec: dict[str, Any]) -> None:
    """SCRUM-21 R14, R15: search works with or without a session, never 401."""
    operation = spec["paths"]["/courses/search"]["get"]
    assert operation["x-roles"] == ["public"]
    assert operation["security"] == [{}, {"sessionCookie": []}]
    assert "401" not in operation["responses"]


def test_course_search_filters_take_several_values(spec: dict[str, Any]) -> None:
    """SCRUM-21 R3, Q5: dept, day and time repeat in the query, as ?day=1&day=3."""
    parameters = {p["name"]: p for p in spec["paths"]["/courses/search"]["get"]["parameters"]}
    items = {}
    for name in ("dept", "day", "time"):
        parameter = parameters[name]
        assert parameter["schema"]["type"] == "array", name
        assert parameter.get("style", "form") == "form", name
        assert parameter.get("explode", True) is True, name
        items[name] = parameter["schema"]["items"]
    assert items["dept"] == {"type": "string", "maxLength": 32}
    assert items["day"] == {"type": "integer", "minimum": 1, "maximum": 7}
    assert items["time"]["type"] == "string"
    assert items["time"]["pattern"].startswith("^")
    for name in ("q", "mode", "limit", "offset"):
        assert parameters[name]["schema"]["type"] != "array", name


def test_every_app_route_is_in_contract(spec: dict[str, Any]) -> None:
    specified = {(method, path) for method, path, _ in operations(spec)}
    unspecified = []
    for route in create_app().routes:
        if not isinstance(route, APIRoute):
            continue
        assert route.path.startswith(API_PREFIX), f"{route.path} is not under {API_PREFIX}"
        path = route.path.removeprefix(API_PREFIX)
        unspecified += [
            f"{method} {route.path}"
            for method in sorted(route.methods)
            if (method.lower(), path) not in specified
        ]
    assert not unspecified, f"routes missing from docs/api/openapi.yaml: {unspecified}"
