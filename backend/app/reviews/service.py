"""Business logic of reviews: the public form of a review (SCRUM-30 R3)."""

import logging
from collections.abc import Mapping
from typing import Any

logger = logging.getLogger(__name__)

PUBLIC_FIELDS = ("review_id", "course_id", "rating", "review_text", "created_at", "updated_at")


def to_public_review(fields: Mapping[str, Any]) -> dict[str, Any]:
    """The only form of a review that may leave the backend. `fields` is not changed.

    Copies the public fields by name, so a column added later stays internal until it is listed
    here. A `student_id` is dropped with a warning that gives the review id only.
    """
    public = {name: fields[name] for name in PUBLIC_FIELDS}
    if "student_id" in fields:
        logger.warning(
            "student_id dropped from a public review (review_id=%s)", public["review_id"]
        )
    return public
