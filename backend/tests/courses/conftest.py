"""Helpers for the course API tests: a client on the test transaction and contract schemas."""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
from sqlalchemy.orm import Session

from app.shared.db import get_session

CONTRACT = Path(__file__).resolve().parents[3] / "docs" / "api" / "openapi.yaml"
CONTRACT_URI = "urn:modhub:openapi"


@pytest.fixture(scope="session")
def contract() -> dict[str, Any]:
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def contract_schema(contract: dict[str, Any]) -> Callable[[str], Draft202012Validator]:
    """A validator for one schema of components.schemas, following its $refs."""
    registry = Registry().with_resource(
        CONTRACT_URI, Resource.from_contents(contract, default_specification=DRAFT202012)
    )

    def validator(name: str) -> Draft202012Validator:
        return Draft202012Validator(
            {"$ref": f"{CONTRACT_URI}#/components/schemas/{name}"}, registry=registry
        )

    return validator


@pytest.fixture
def api(app: FastAPI, client: TestClient, db_session: Session) -> Iterator[TestClient]:
    """The test client, reading through `db_session`: what a test adds is rolled back after it."""
    app.dependency_overrides[get_session] = lambda: db_session
    yield client
