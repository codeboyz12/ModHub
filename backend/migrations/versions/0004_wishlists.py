"""Create the wishlists table (SCRUM-25 T1).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-25

wishlists: one row per course a student saved, keyed by the pair, so a student saves a course
once. Deleting the student deletes their rows. A course that is in a wishlist cannot be deleted
until SCRUM-33 agrees a delete flow (SCRUM-25 Q1). student_id never leaves the backend.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "wishlists",
        sa.Column("student_id", UUID(as_uuid=True), nullable=False),
        sa.Column("course_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        # Also serves "the wishlist of one student", because student_id comes first (Q2).
        sa.PrimaryKeyConstraint("student_id", "course_id", name="wishlists_pkey"),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["users.user_id"],
            name="wishlists_student_id_fkey",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.course_id"],
            name="wishlists_course_id_fkey",
            ondelete="RESTRICT",
        ),
    )
    # For counting the students per course (SCRUM-35).
    op.create_index("ix_wishlists_course_id", "wishlists", ["course_id"])


def downgrade() -> None:
    op.drop_index("ix_wishlists_course_id", table_name="wishlists")
    op.drop_table("wishlists")
