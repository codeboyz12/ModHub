"""Settings of the local stack files that the review of #33 asked for (SCRUM-14 T11, design §6)."""

import re
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
CADDYFILE = ROOT / "proxy" / "Caddyfile"
COMPOSE = ROOT / "docker-compose.yml"


def default_log_block() -> list[str]:
    """Lines of the `log default { ... }` block in the Caddyfile's global options."""
    lines = CADDYFILE.read_text(encoding="utf-8").splitlines()
    start = next((i for i, line in enumerate(lines) if line.strip() == "log default {"), None)
    assert start is not None, "Caddyfile has no `log default` block"
    depth = 0
    for end in range(start, len(lines)):
        depth += lines[end].count("{") - lines[end].count("}")
        if depth == 0:
            return [line.strip() for line in lines[start : end + 1]]
    raise AssertionError("`log default` block is not closed")


def uri_regexp() -> re.Pattern[str]:
    for line in default_log_block():
        match = re.fullmatch(r'request>uri regexp (\S+) ""', line)
        if match:
            return re.compile(match.group(1))
    raise AssertionError('no `request>uri regexp <pattern> ""` filter in `log default`')


def test_caddy_logs_drop_the_query_string() -> None:
    # Caddy's error log (for example when the API is down) carries request>uri.
    pattern = uri_regexp()
    assert pattern.sub("", "/api/courses/search?q=Somchai&dept=MTH") == "/api/courses/search"
    assert pattern.sub("", "/search?q=%E0%B8%AA") == "/search"
    assert pattern.sub("", "/api/health") == "/api/health"


def test_caddy_logs_drop_request_headers() -> None:
    # A Referer header holds the page URL, query string included.
    assert "request>headers delete" in default_log_block()


def test_db_healthcheck_waits_for_the_tcp_listener() -> None:
    compose: dict[str, Any] = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))
    check = " ".join(compose["services"]["db"]["healthcheck"]["test"])
    assert "pg_isready -h 127.0.0.1 " in check
