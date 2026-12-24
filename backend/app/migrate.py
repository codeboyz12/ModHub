"""Apply every database migration: `uv run python -m app.migrate`.

Upgrades the database in DATABASE_URL to the newest migration (Alembic calls it "head") and
prints one line on stdout: `Applied N migration(s), now at <rev>`. Running it again applies
nothing and prints `Applied 0 migration(s)`. Alembic's own log lines go to stderr.
The container runs this command before it starts the API.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, pool

from app.shared.config import get_settings

# Found from this file, not from the current directory, so the command works from anywhere.
ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"


def alembic_config() -> Config:
    return Config(str(ALEMBIC_INI))


def current_revisions(database_url: str) -> tuple[str, ...]:
    """The revisions the database is at: empty before the first migration."""
    engine = create_engine(database_url, poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            return MigrationContext.configure(connection).get_current_heads()
    finally:
        engine.dispose()


def main() -> None:
    config = alembic_config()
    database_url = get_settings().database_url

    # Migrations after the database's current revision, up to and including head.
    before = current_revisions(database_url)
    pending = list(ScriptDirectory.from_config(config).iterate_revisions("head", before))

    command.upgrade(config, "head")

    after = current_revisions(database_url)
    print(f"Applied {len(pending)} migration(s), now at {', '.join(after) or 'base'}")


if __name__ == "__main__":
    main()
