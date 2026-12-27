"""No schema or parameter of docs/api/openapi.yaml holds a student id (SCRUM-30 R2)."""

from collections.abc import Iterator
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
import yaml

CONTRACT = Path(__file__).resolve().parents[3] / "docs" / "api" / "openapi.yaml"
FORBIDDEN = "student_id"
PARAMETER_PLACES = ("query", "path", "header", "cookie")

Location = tuple[str | int, ...]


@pytest.fixture
def spec() -> dict[str, Any]:
    loaded = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict), f"{CONTRACT} is empty or not a YAML mapping"
    return loaded


def student_id_locations(node: Any, at: Location = ()) -> Iterator[Location]:
    """Every place below `node` that names `student_id`: a key, a `required` list, a parameter.

    Walks the whole document, so it needs no list of schema keywords. A `$ref` is not followed:
    its target is in the same file and is walked too.
    """
    if isinstance(node, dict):
        if node.get("name") == FORBIDDEN and node.get("in") in PARAMETER_PLACES:
            yield (*at, "name")
        for key, value in node.items():
            if key == FORBIDDEN:
                yield (*at, key)
            if key == "required" and isinstance(value, list) and FORBIDDEN in value:
                yield (*at, key)
            yield from student_id_locations(value, (*at, key))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from student_id_locations(value, (*at, index))


def test_no_schema_has_student_id(spec: dict[str, Any]) -> None:
    found = ["/".join(map(str, location)) for location in student_id_locations(spec)]
    assert not found, f"student_id in docs/api/openapi.yaml: {found}"


LEAK = {"type": "object", "properties": {FORBIDDEN: {"type": "string"}}}
IN_LEAK: Location = ("properties", FORBIDDEN)
SCHEMAS: Location = ("components", "schemas")
PARAMETER: Location = ("paths", "/courses/search", "get", "parameters", 0)
RESPONSE_SCHEMA: Location = (
    *("paths", "/health", "get", "responses", "200", "content"),
    *("application/json", "schema"),
)


@pytest.mark.parametrize(
    ("target", "content", "found_at"),
    [
        pytest.param((*SCHEMAS, "Leak"), LEAK, IN_LEAK, id="top-level"),
        pytest.param(
            (*SCHEMAS, "Leak"),
            {"properties": {"author": LEAK}},
            ("properties", "author", *IN_LEAK),
            id="nested-object",
        ),
        pytest.param(
            (*SCHEMAS, "Leak"),
            {"properties": {"reviews": {"type": "array", "items": LEAK}}},
            ("properties", "reviews", "items", *IN_LEAK),
            id="array-items",
        ),
        pytest.param(
            (*SCHEMAS, "Leak"), {"allOf": [{}, LEAK]}, ("allOf", 1, *IN_LEAK), id="all-of"
        ),
        pytest.param(RESPONSE_SCHEMA, LEAK, IN_LEAK, id="inline-response"),
        *(
            pytest.param(
                PARAMETER, {"name": FORBIDDEN, "in": place}, ("name",), id=f"{place}-param"
            )
            for place in PARAMETER_PLACES
        ),
    ],
)
def test_student_id_is_found_at_any_depth(
    spec: dict[str, Any], target: Location, content: dict[str, Any], found_at: Location
) -> None:
    put(spec, target, content)
    assert list(student_id_locations(spec)) == [(*target, *found_at)]


def test_student_id_is_found_in_required(spec: dict[str, Any]) -> None:
    target = (*SCHEMAS, "Leak")
    put(spec, target, {"type": "object", "required": ["rating", FORBIDDEN]})
    assert list(student_id_locations(spec)) == [(*target, "required")]


def put(spec: dict[str, Any], target: Location, content: dict[str, Any]) -> None:
    """Put a copy of `content` at `target` in the loaded contract. The file is not changed."""
    node: Any = spec
    for key in target[:-1]:
        node = node[key]
    node[target[-1]] = deepcopy(content)
