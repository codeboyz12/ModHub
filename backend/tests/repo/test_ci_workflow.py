"""The CI workflow runs lint, unit and contract jobs on main and on pull requests (SCRUM-14 R12),
starts the Docker stack on a clean checkout (`stack-smoke`, R3 and R4), and deploys to staging
only after every job passed on main (`deploy-staging`, R13 and R14)."""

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


def test_deploy_needs_every_other_job() -> None:
    """R14: a failed job (or one left out of `needs`) must stop the staging deploy."""
    jobs = load_workflow()["jobs"]
    deploy = jobs["deploy-staging"]

    assert set(deploy["needs"]) == set(jobs) - {"deploy-staging"}
    # `always()` or `failure()` in the condition would run the deploy after a failed job.
    assert "always()" not in deploy["if"] and "failure()" not in deploy["if"]
    assert not deploy.get("continue-on-error", False)


def test_deploy_only_on_push_to_main() -> None:
    """R13: pull requests never deploy; a push to main does."""
    deploy = load_workflow()["jobs"]["deploy-staging"]

    assert deploy["if"] == "github.event_name == 'push' && github.ref == 'refs/heads/main'"
    assert deploy["environment"]["name"] == "staging"


def test_deploy_keeps_secrets_out_of_the_workflow_and_checks_the_commit() -> None:
    """R13: the hooks come from the `staging` environment, and the smoke step waits until
    staging serves this commit."""
    text = WORKFLOW.read_text(encoding="utf-8")
    run_lines = "\n".join(
        step.get("run", "") for step in load_workflow()["jobs"]["deploy-staging"]["steps"]
    )

    assert "api.render.com/deploy/" not in text
    assert "secrets.RENDER_DEPLOY_HOOK_API" in text
    assert "secrets.RENDER_DEPLOY_HOOK_PROXY" in text
    assert "ref=$GITHUB_SHA" in run_lines
    assert "/api/health" in run_lines and ".version" in run_lines
    assert '"$api" = "$GITHUB_SHA"' in run_lines
    assert "GITHUB_STEP_SUMMARY" in run_lines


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
