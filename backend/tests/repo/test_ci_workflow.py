"""The CI workflow runs lint, unit and contract jobs on main and on pull requests (SCRUM-14 R12),
and starts the Docker stack on a clean checkout (`stack-smoke`, R3 and R4)."""

from pathlib import Path
from typing import Any

import yaml

WORKFLOW = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "ci.yml"

# Each job, and the commands it must run. One job is one line on the pull request.
REQUIRED_COMMANDS = {
    "backend-lint": ["uv sync --locked", "uv run ruff check .", "uv run ruff format --check ."],
    "backend-test": ["uv sync --locked", "uv run pytest"],
    "frontend-lint": ["npm ci", "npm run lint", "npm run typecheck"],
    "frontend-test": ["npm ci", "npm run test", "npm run build"],
    "contract": [
        "uv run pytest tests/contract",
        "npm run gen:api",
        "git diff --exit-code -- frontend/src/shared/api/schema.d.ts",
    ],
    "acceptance": ["uv sync --locked", "uv run pytest ../tests/acceptance"],
    "stack-smoke": [
        "docker compose build",
        "docker compose up -d",
        "http://localhost:8080/api/health",
        "-ge 10000",
        "docker compose down -v",
    ],
}


def load_workflow() -> dict[Any, Any]:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def test_runs_on_push_to_main_and_pull_requests() -> None:
    workflow = load_workflow()
    # PyYAML follows YAML 1.1 and reads the bare key `on` as the boolean True.
    triggers = workflow.get("on", workflow.get(True))

    assert triggers["push"]["branches"] == ["main"]
    assert triggers["pull_request"]["branches"] == ["main"]
    for event in ("push", "pull_request"):
        # A path filter could skip a required check, and a skipped check blocks the merge.
        assert "paths" not in triggers[event]
        assert "paths-ignore" not in triggers[event]


def test_has_lint_unit_and_contract_jobs() -> None:
    jobs = load_workflow()["jobs"]

    for name, commands in REQUIRED_COMMANDS.items():
        assert name in jobs, f"missing job {name}"
        job = jobs[name]
        # The job must always run, and its failure must show as a failed line.
        assert "if" not in job, f"{name} must not be conditional"
        assert not job.get("continue-on-error", False), f"{name} must not hide failures"
        run_lines = "\n".join(step.get("run", "") for step in job["steps"])
        for command in commands:
            assert command in run_lines, f"{name} does not run `{command}`"


def test_stack_smoke_starts_the_clock_once_the_database_is_ready() -> None:
    # R4 (changed 2026-12-25): the 10 s bound covers the api and the proxy, not the first
    # start of PostgreSQL. So the db must be healthy before the clock starts.
    steps = load_workflow()["jobs"]["stack-smoke"]["steps"]
    health = next(step["run"] for step in steps if "-ge 10000" in step.get("run", ""))
    lines = [line.strip() for line in health.splitlines()]

    wait_db = lines.index("docker compose up -d --wait db")
    clock = next(i for i, line in enumerate(lines) if line.startswith("start=$(date"))
    up_all = lines.index("docker compose up -d")
    assert wait_db < clock < up_all
