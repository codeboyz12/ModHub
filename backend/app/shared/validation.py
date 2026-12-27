"""Shared request-parameter types and the conversion of validation errors to `invalid_params`.

Every handler validates its input with these types before any business logic runs (SCRUM-14
R10). Put the parameters of an endpoint in one Pydantic model and take it as
`Annotated[Model, Query()]`, so an invalid value is rejected with 400 `validation_error` and
never reaches a service:

    class SearchParams(BaseModel):
        q: SearchText | None = None
        day: list[DayOfWeek] = []
        limit: Limit = DEFAULT_LIMIT
        offset: Offset = DEFAULT_OFFSET

    @router.get("/courses/search")
    def search(params: Annotated[SearchParams, Query()]) -> SearchResponse: ...

Add `NoNul` to any other free-text field, for example
`account_id: Annotated[str, StringConstraints(max_length=64), NoNul]`.

The rules match docs/api/openapi.yaml. A reason never repeats the value the user sent, nor a
key the user made up (docs/adr/0002-error-format.md).
"""

from collections.abc import Iterable, Mapping
from typing import Annotated, Any

from pydantic import AfterValidator, Field, StringConstraints
from pydantic_core import PydanticCustomError

_CLOCK = r"([01][0-9]|2[0-3]):[0-5][0-9]"

DEFAULT_LIMIT = 20
DEFAULT_OFFSET = 0


def _start_before_end(window: str) -> str:
    start, end = window.split("-")
    # Zero-padded HH:MM strings sort in time order.
    if start >= end:
        raise PydanticCustomError(
            "time_window_order", "the start time must be earlier than the end time"
        )
    return window


def _reject_nul(value: str) -> str:
    if "\x00" in value:
        raise PydanticCustomError("nul_character", "must not contain the NUL character")
    return value


NoNul = AfterValidator(_reject_nul)
"""Rejects text that holds the NUL character, which PostgreSQL text cannot store. Add it to
any free-text field: `Annotated[str, StringConstraints(max_length=64), NoNul]`."""

DayOfWeek = Annotated[int, Field(ge=1, le=7)]
"""ISO day of the week: 1 is Monday, 7 is Sunday."""

ClockTime = Annotated[str, StringConstraints(pattern=rf"^{_CLOCK}$")]
"""24-hour time HH:MM, Asia/Bangkok."""

TimeWindow = Annotated[
    str, StringConstraints(pattern=rf"^{_CLOCK}-{_CLOCK}$"), AfterValidator(_start_before_end)
]
"""Time range HH:MM-HH:MM. The first time must be earlier than the second."""

Limit = Annotated[int, Field(ge=1, le=50)]
"""Page size, 1 to 50. Default DEFAULT_LIMIT."""

Offset = Annotated[int, Field(ge=0, le=2**63 - 1)]
"""Items to skip, 0 to 2**63 - 1 (the largest PostgreSQL bigint). Default DEFAULT_OFFSET."""

SearchText = Annotated[str, StringConstraints(max_length=300), NoNul]
"""Free search text, at most 300 characters (Unicode code points), without NUL."""


# Reasons are written here from the error type and the rule's own limits (`ctx`), never from
# Pydantic's message or the input, so the value the user sent cannot leak into a response.
_REASONS: dict[str, str] = {
    "missing": "is required",
    # Named by the object that holds the field, never by the key the user sent.
    "extra_forbidden": "has a field that is not allowed",
    "int_parsing": "must be an integer",
    "int_type": "must be an integer",
    "int_from_float": "must be an integer",
    "bool_parsing": "must be true or false",
    "string_type": "must be a string",
    "string_pattern_mismatch": "has the wrong format",
    "string_too_short": "must be at least {min_length} characters",
    "string_too_long": "must be at most {max_length} characters",
    "greater_than": "must be greater than {gt}",
    "greater_than_equal": "must be at least {ge}",
    "less_than": "must be less than {lt}",
    "less_than_equal": "must be at most {le}",
    "literal_error": "must be one of {expected}",
    "enum": "must be one of {expected}",
    "json_invalid": "is not valid JSON",
    "model_attributes_type": "must be a JSON object",
    "dict_type": "must be a JSON object",
    "list_type": "must be a list",
    "time_window_order": "the start time must be earlier than the end time",
    "nul_character": "must not contain the NUL character",
    "site_path": "must be a path on this site",
}
_DEFAULT_REASON = "is invalid"
_LOCATIONS = {"query", "path", "body"}


def _reason(error: Mapping[str, Any]) -> str:
    template = _REASONS.get(error.get("type", ""), _DEFAULT_REASON)
    try:
        return template.format(**error.get("ctx", {}))
    except (KeyError, IndexError):
        return _DEFAULT_REASON


def _name(where: str, rest: Iterable[Any]) -> str:
    # List positions (ints) are dropped: every bad value of `day=8&day=9` belongs to `day`.
    # Union inputs are not supported yet: Pydantic puts the union member's tag in `loc`, so
    # the tag would show up in the name.
    parts = [str(part) for part in rest if not isinstance(part, int)]
    # A body that cannot be parsed, or is missing, has no field name of its own.
    return ".".join(parts) if parts else where


def to_invalid_params(errors: Iterable[Mapping[str, Any]]) -> list[dict[str, str]]:
    """Turn Pydantic validation errors into the contract's `InvalidParam` list.

    One entry per field: when one field has several errors, the first one gives the reason.
    A field that is not allowed is named by the object that holds it (`body` or `query` at the
    top level), because its key is user input.
    """
    found: dict[tuple[str, str], str] = {}
    for error in errors:
        loc = list(error.get("loc", ()))
        if loc and loc[0] in _LOCATIONS:
            where, rest = str(loc[0]), loc[1:]
        else:
            # The contract allows only query, path and body. No endpoint reads headers or
            # cookies as parameters, so any other location is reported as the body.
            where, rest = "body", loc
        if error.get("type") == "extra_forbidden":
            rest = rest[:-1]
        found.setdefault((where, _name(where, rest)), _reason(error))
    return [
        {"name": name, "in": where, "reason": reason} for (where, name), reason in found.items()
    ]
