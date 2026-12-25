"""The ERD docs/erd.md (SCRUM-14 R1)."""

import re
from pathlib import Path

ERD = Path(__file__).resolve().parents[3] / "docs" / "erd.md"
CORE_TABLES = {
    "users",
    "auth_sessions",
    "courses",
    "sections",
    "course_programmes",
    "wishlists",
    "reviews",
    "promos",
    "course_embeddings",
}


def mermaid_entities(markdown: str) -> dict[str, str]:
    """Map each entity of the first Mermaid diagram to the text of its attribute block."""
    diagram = re.search(r"```mermaid\n(.*?)```", markdown, re.DOTALL)
    assert diagram, f"{ERD} has no Mermaid diagram"
    blocks = re.findall(r"^\s*(\w+)\s*\{(.*?)\}", diagram.group(1), re.DOTALL | re.MULTILINE)
    return dict(blocks)


def test_erd_lists_every_core_entity_with_primary_key() -> None:
    assert ERD.exists(), f"{ERD} is missing"
    entities = mermaid_entities(ERD.read_text(encoding="utf-8"))

    missing = sorted(CORE_TABLES - entities.keys())
    assert not missing, f"tables missing from the ERD: {missing}"

    without_key = sorted(name for name in CORE_TABLES if not re.search(r"\bPK\b", entities[name]))
    assert not without_key, f"tables without a primary key: {without_key}"
