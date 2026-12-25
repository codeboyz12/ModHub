"""Courses, their sections and the programmes they are open to (SCRUM-19 design §4, docs/erd.md).

Migration 0003 creates these tables; the models only describe them.
"""

import uuid
from datetime import datetime, time

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    SmallInteger,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.auth import User
from app.shared.db import Base


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (CheckConstraint("credits >= 0", name="courses_credits_check"),)

    course_id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    code: Mapped[str] = mapped_column(Text, unique=True)
    name_th: Mapped[str] = mapped_column(Text)
    name_en: Mapped[str | None] = mapped_column(Text)
    detail: Mapped[str | None] = mapped_column(Text)
    # Department code, the `dept` search filter.
    department: Mapped[str] = mapped_column(Text)
    credits: Mapped[int] = mapped_column(SmallInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Section(Base):
    __tablename__ = "sections"
    __table_args__ = (
        UniqueConstraint("course_id", "section_no", name="sections_course_id_section_no_key"),
        CheckConstraint("day_of_week BETWEEN 1 AND 7", name="sections_day_of_week_check"),
        CheckConstraint("end_time > start_time", name="sections_end_after_start_check"),
    )

    section_id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey(Course.course_id, ondelete="CASCADE"))
    section_no: Mapped[str] = mapped_column(Text)
    # The instructor's user (SCRUM-19 Q5). Kept as null when that user is deleted.
    instructor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(User.user_id, ondelete="SET NULL")
    )
    # ISO day of the week: 1 is Monday, 7 is Sunday.
    day_of_week: Mapped[int] = mapped_column(SmallInteger)
    # Local times of the timetable (Asia/Bangkok), not instants.
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)


class CourseProgramme(Base):
    """One programme a course is open to. A course without any row is open to every programme."""

    __tablename__ = "course_programmes"

    course_id: Mapped[int] = mapped_column(
        ForeignKey(Course.course_id, ondelete="CASCADE"), primary_key=True
    )
    # The same codes as `users.programme`.
    programme: Mapped[str] = mapped_column(Text, primary_key=True)
