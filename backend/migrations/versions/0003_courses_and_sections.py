"""Create the courses, sections and course_programmes tables (SCRUM-19 T1).

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-25

courses: one row per course, matched by its unique code.
sections: one row per section of a course, deleted with the course. instructor_id points to
the instructor's user and becomes null when that user is deleted.
course_programmes: the programmes a course is open to. A course without any row is open to
every programme (SCRUM-19 R14, ADR 0005).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "courses",
        sa.Column("course_id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("name_th", sa.Text(), nullable=False),
        sa.Column("name_en", sa.Text(), nullable=True),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("department", sa.Text(), nullable=False),
        sa.Column("credits", sa.SmallInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("course_id", name="courses_pkey"),
        sa.UniqueConstraint("code", name="courses_code_key"),
        sa.CheckConstraint("credits >= 0", name="courses_credits_check"),
    )
    op.create_table(
        "sections",
        sa.Column("section_id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("course_id", sa.BigInteger(), nullable=False),
        sa.Column("section_no", sa.Text(), nullable=False),
        sa.Column("instructor_id", UUID(as_uuid=True), nullable=True),
        sa.Column("day_of_week", sa.SmallInteger(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.PrimaryKeyConstraint("section_id", name="sections_pkey"),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.course_id"],
            name="sections_course_id_fkey",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["instructor_id"],
            ["users.user_id"],
            name="sections_instructor_id_fkey",
            ondelete="SET NULL",
        ),
        # Also serves "the sections of a course", because course_id comes first.
        sa.UniqueConstraint("course_id", "section_no", name="sections_course_id_section_no_key"),
        sa.CheckConstraint("day_of_week BETWEEN 1 AND 7", name="sections_day_of_week_check"),
        sa.CheckConstraint("end_time > start_time", name="sections_end_after_start_check"),
    )
    op.create_table(
        "course_programmes",
        sa.Column("course_id", sa.BigInteger(), nullable=False),
        sa.Column("programme", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("course_id", "programme", name="course_programmes_pkey"),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.course_id"],
            name="course_programmes_course_id_fkey",
            ondelete="CASCADE",
        ),
    )


def downgrade() -> None:
    op.drop_table("course_programmes")
    op.drop_table("sections")
    op.drop_table("courses")
