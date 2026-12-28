"""Add the search indexes (SCRUM-21 T6, R13).

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-27

btree on the columns the filters compare, and GIN trigram on the text the keyword search matches.
The keyword search uses ILIKE, which `gin_trgm_ops` supports on the plain column. `pg_trgm` is
enabled by 0001. With 30 courses PostgreSQL may still read whole tables, because that is faster:
the indexes matter when the data grows (SCRUM-21 design §4).
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (index, table, columns)
BTREE = [
    ("ix_courses_department", "courses", ["department"]),
    ("ix_sections_day_of_week_start_time", "sections", ["day_of_week", "start_time"]),
    ("ix_sections_instructor_id", "sections", ["instructor_id"]),
]
# (index, table, column)
TRIGRAM = [
    ("ix_courses_code_trgm", "courses", "code"),
    ("ix_courses_name_th_trgm", "courses", "name_th"),
    ("ix_courses_name_en_trgm", "courses", "name_en"),
    ("ix_users_name_trgm", "users", "name"),
]


def upgrade() -> None:
    for name, table, columns in BTREE:
        op.create_index(name, table, columns)
    for name, table, column in TRIGRAM:
        op.create_index(
            name,
            table,
            [column],
            postgresql_using="gin",
            postgresql_ops={column: "gin_trgm_ops"},
        )


def downgrade() -> None:
    for name, table, _ in reversed(BTREE + TRIGRAM):
        op.drop_index(name, table_name=table)
