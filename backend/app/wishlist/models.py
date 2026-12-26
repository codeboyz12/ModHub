"""Courses a student saved for later (SCRUM-25 design §4, docs/erd.md).

Migration 0004 creates this table; the model only describes it. `student_id` never leaves the
backend (SCRUM-25 design §6). The database does not check that the user is a student: the
endpoint of SCRUM-26 checks the role.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.auth import User
from app.courses import Course
from app.shared.db import Base


class Wishlist(Base):
    """One course one student saved. The pair is the primary key, so it is saved once."""

    __tablename__ = "wishlists"

    # Deleting the student deletes their rows.
    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(User.user_id, ondelete="CASCADE"), primary_key=True
    )
    # A course that is in a wishlist cannot be deleted (SCRUM-25 Q1).
    course_id: Mapped[int] = mapped_column(
        ForeignKey(Course.course_id, ondelete="RESTRICT"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
