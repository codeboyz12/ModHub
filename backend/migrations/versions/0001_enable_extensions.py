"""Enable the PostgreSQL extensions vector and pg_trgm.

Revision ID: 0001
Revises:
Create Date: 2026-12-23

vector (pgvector) stores course embeddings for semantic search.
pg_trgm gives trigram indexes for keyword search on course codes and names.
This migration creates no table: each story adds its own tables in its own migration.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Enable both extensions. IF NOT EXISTS keeps it safe on a database that has them."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")


def downgrade() -> None:
    """Drop both extensions. Fails, and changes nothing, while a column or index still uses one."""
    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
    op.execute("DROP EXTENSION IF EXISTS vector")
