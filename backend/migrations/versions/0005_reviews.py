"""Create the reviews table (SCRUM-30 T1).

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-26

reviews: one review per student and course. Deleting the student keeps the review and sets
student_id to null. A course that has reviews cannot be deleted (SCRUM-30 Q4). student_id never
leaves the backend.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "reviews",
        sa.Column("review_id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("course_id", sa.BigInteger(), nullable=False),
        sa.Column("student_id", UUID(as_uuid=True), nullable=True),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("review_text", sa.String(2000), nullable=False),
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
        sa.PrimaryKeyConstraint("review_id", name="reviews_pkey"),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.course_id"],
            name="reviews_course_id_fkey",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["users.user_id"],
            name="reviews_student_id_fkey",
            ondelete="SET NULL",
        ),
        # Nulls count as different, so a course keeps every review whose student was deleted.
        sa.UniqueConstraint("student_id", "course_id", name="reviews_student_id_course_id_key"),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="reviews_rating_check"),
    )
    # For reading the reviews of one course (SCRUM-31).
    op.create_index("ix_reviews_course_id", "reviews", ["course_id"])


def downgrade() -> None:
    op.drop_index("ix_reviews_course_id", table_name="reviews")
    op.drop_table("reviews")
