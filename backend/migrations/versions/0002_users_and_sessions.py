"""Create the users and auth_sessions tables (SCRUM-16 T1).

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-24

users: one row per account. external_id is the login provider's id (the test account now,
the SSO subject later): never returned, never logged. programme is null for instructors,
admins and students whose programme is not known.
auth_sessions: one row per sign-in. token_hash is the SHA-256 of the cookie value; the cookie
value itself is never stored. Deleting a user deletes their sessions.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("user_id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()")),
        sa.Column("external_id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("programme", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("user_id", name="users_pkey"),
        sa.UniqueConstraint("external_id", name="users_external_id_key"),
        sa.CheckConstraint("role IN ('student', 'instructor', 'admin')", name="users_role_check"),
    )
    op.create_table(
        "auth_sessions",
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("user_id", UUID(as_uuid=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("token_hash", name="auth_sessions_pkey"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name="auth_sessions_user_id_fkey",
            ondelete="CASCADE",
        ),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_auth_sessions_user_id", table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_table("users")
