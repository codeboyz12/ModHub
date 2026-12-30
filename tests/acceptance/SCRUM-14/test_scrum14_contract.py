"""SCRUM-14 AC1: ERD และ OpenAPI contract ครอบคลุมทุก endpoint

AC2 (the menus) and AC3 (CI and staging) are checked by hand, in the pull request.
"""

import re
from pathlib import Path

import yaml
from sqlalchemy import inspect

DOCS = Path(__file__).resolve().parents[3] / "docs"


def endpoints(document):
    """Every (method, path) of an OpenAPI document, without the /api in front."""
    return {
        (method, path.removeprefix("/api"))
        for path, item in document["paths"].items()
        for method in item
        if method in {"get", "post", "put", "patch", "delete"}
    }


def tables_in_erd():
    """Each table of the diagram in docs/erd.md, with its column names."""
    markdown = (DOCS / "erd.md").read_text(encoding="utf-8")
    diagram = re.search(r"```mermaid\n(.*?)```", markdown, re.DOTALL).group(1)
    return {
        table: set(re.findall(r"^ +\w+ (\w+)", columns, re.MULTILINE))
        for table, columns in re.findall(r"^ +(\w+) \{\n(.*?)^ +\}", diagram, re.M | re.S)
    }


def test_ac1_contract_has_every_endpoint_of_the_app(app):
    contract = yaml.safe_load((DOCS / "api" / "openapi.yaml").read_text(encoding="utf-8"))

    # The contract may be ahead of the app: the team writes it before the code.
    missing = endpoints(app.openapi()) - endpoints(contract)
    assert not missing, f"endpoints of the app missing from the contract: {sorted(missing)}"


def test_ac1_erd_has_every_table_and_column_of_the_database(migrated_engine):
    database = inspect(migrated_engine)
    # alembic_version belongs to the migration tool, not to the design.
    real = {
        table: {column["name"] for column in database.get_columns(table)}
        for table in database.get_table_names()
        if table != "alembic_version"
    }
    erd = tables_in_erd()

    # A planned table may be in the ERD only. A table that exists must match exactly, because
    # docs/erd.md says its columns change in the same pull request as the migration.
    assert {table: erd.get(table) for table in real} == real
