"""Helpers for the shared error tests: check a response against the contract `Problem` schema."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

CONTRACT = Path(__file__).resolve().parents[3] / "docs" / "api" / "openapi.yaml"
CONTRACT_URI = "urn:modhub:openapi"


@pytest.fixture(scope="session")
def problem_validator() -> Draft202012Validator:
    """Validates against components.schemas.Problem, following its $ref to InvalidParam."""
    spec = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    registry = Registry().with_resource(
        CONTRACT_URI, Resource.from_contents(spec, default_specification=DRAFT202012)
    )
    return Draft202012Validator(
        {"$ref": f"{CONTRACT_URI}#/components/schemas/Problem"}, registry=registry
    )


@pytest.fixture
def assert_problem(
    problem_validator: Draft202012Validator,
) -> Callable[[httpx.Response, int, str], dict[str, Any]]:
    """Assert the response is a problem document with this status and code; return its body."""

    def check(response: httpx.Response, status: int, code: str) -> dict[str, Any]:
        assert response.status_code == status
        assert response.headers["content-type"] == "application/problem+json"
        body = response.json()
        problem_validator.validate(body)
        assert body["status"] == status
        assert body["code"] == code
        assert body["type"] == "about:blank"
        assert body["instance"] == response.request.url.path
        return body

    return check
