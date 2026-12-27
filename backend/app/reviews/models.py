"""Reviews students write about courses (SCRUM-30 design §4, docs/erd.md).

Migration 0005 creates this table; the model only describes it. `student_id` never leaves the
backend: never return it and never log it (SCRUM-30 design §6).
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.auth import User
from app.courses import Course
from app.shared.db import Base


class Review(Base):
    """One student's review of one course."""

    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", name="reviews_student_id_course_id_key"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="reviews_rating_check"),
    )

    review_id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    # A course that has reviews cannot be deleted (SCRUM-30 Q4).
    course_id: Mapped[int] = mapped_column(
        ForeignKey(Course.course_id, ondelete="RESTRICT"), index=True
    )
    # Null once the student is deleted: the review stays without its author (SCRUM-30 Q4).
    student_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(User.user_id, ondelete="SET NULL")
    )
    rating: Mapped[int] = mapped_column(SmallInteger)
    review_text: Mapped[str] = mapped_column(String(2000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        # Leaves out student_id, and review_text because a text can name its author.
        return (
            f"Review(review_id={self.review_id}, course_id={self.course_id}, rating={self.rating})"
        )
