"""The Caddy proxy listens on one port only (SCRUM-14 T12, ADR 0004).

Render sends its health check to a port the container listens on. With Caddy's admin
endpoint on, 127.0.0.1:2019 was open too, Render picked it, and the deploy failed with
403 "host not allowed".
"""

from pathlib import Path

CADDYFILE = Path(__file__).resolve().parents[3] / "proxy" / "Caddyfile"


def global_options() -> list[str]:
    # The global options block is the first block of the file, opened by a bare "{".
    lines = [line.strip() for line in CADDYFILE.read_text(encoding="utf-8").splitlines()]
    code = [line for line in lines if line and not line.startswith("#")]
    assert code[0] == "{", "the Caddyfile must start with a global options block"
    return code[1 : code.index("}")]


def test_caddy_admin_endpoint_is_off() -> None:
    assert "admin off" in global_options()
