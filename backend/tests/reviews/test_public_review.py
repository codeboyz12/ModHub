"""The public form of a review never holds the student id (SCRUM-30 R3)."""

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.reviews import to_public_review

STUDENT_ID = uuid.UUID("11111111-2222-4333-8444-555555555555")
REVIEW_TEXT = "ฉันชื่อสมชาย สอนดีมาก"
PUBLIC: dict[str, Any] = {
    "review_id": 7012,
    "course_id": 3,
    "rating": 4,
    "review_text": REVIEW_TEXT,
    "created_at": datetime(2026, 12, 1, tzinfo=UTC),
    "updated_at": datetime(2026, 12, 2, tzinfo=UTC),
}


@pytest.mark.parametrize("student_id", [STUDENT_ID, None], ids=["student", "deleted-student"])
def test_student_id_is_dropped_with_one_warning(
    caplog: pytest.LogCaptureFixture, student_id: uuid.UUID | None
) -> None:
    fields = {**PUBLIC, "student_id": student_id}
    before = dict(fields)

    with caplog.at_level(logging.DEBUG):
        public = to_public_review(fields)

    assert public == PUBLIC
    assert fields == before
    (record,) = caplog.records
    assert record.levelno == logging.WARNING
    # The review id is the only value given to the logger.
    assert record.args == (7012,)
    assert "review_id=7012" in record.getMessage()
    assert str(STUDENT_ID) not in caplog.text
    assert REVIEW_TEXT not in caplog.text


def test_review_without_student_id_logs_nothing(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        public = to_public_review(PUBLIC)

    assert public == PUBLIC
    assert public is not PUBLIC
    assert caplog.records == []


def test_unlisted_field_stays_internal() -> None:
    assert to_public_review({**PUBLIC, "student_name": "สมชาย"}) == PUBLIC


@pytest.mark.parametrize("missing", list(PUBLIC))
def test_missing_public_field_is_an_error_naming_it(missing: str) -> None:
    fields = {name: value for name, value in PUBLIC.items() if name != missing}

    with pytest.raises(KeyError) as error:
        to_public_review(fields)

    # The name only: no value of the review reaches the error.
    assert error.value.args == (missing,)
