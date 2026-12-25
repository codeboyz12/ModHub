# 0003 Reverse proxy: Caddy

Status: Accepted, 2026-12-20 (SCRUM-14, architecture §7 item 5). Recorded in SCRUM-14 T11.

## Context
One edge proxy sits in front of the app (architecture §3.1): it serves the React build, forwards `/api/*` to FastAPI and terminates TLS on the production VM. Caddy and Nginx were both open. The local stack, CI and later staging should run the same proxy config, so the config is tested before it is deployed.

## Decision
- Caddy 2, official `caddy:2-alpine` image.
- One image, `proxy/Dockerfile`: a Node 24 stage builds the React app, and Caddy serves it from `/srv`.
- `proxy/Caddyfile`: `/api/*` goes to `{$API_UPSTREAM}` (default `api:8000`) with the path unchanged. Any other path is a file of the build, or falls back to `index.html`, because the app routes in the browser.
- Plain HTTP on port 8080 on a laptop and in CI. On the production VM the site address becomes the real domain, and Caddy obtains and renews its TLS certificate itself. Staging is decided in T12 (ADR 0004).

## Consequences
- The config is a few lines, and HTTPS needs no certbot or renewal job.
- `docker compose up -d` and the CI job `stack-smoke` run the same image, so the proxy rules are tested on every pull request.
- The frontend has no server of its own: a frontend change means rebuilding the proxy image.
- Caddy is less widespread than Nginx, so there are fewer examples for unusual setups.

## Alternatives considered
- Nginx: more widespread, but TLS needs certbot and a renewal job, and the config for an app with client-side routes and an API prefix is longer.
- A Render static site with a rewrite to the API on staging: rejected for now (SCRUM-14 design §8 item 6), because it would not test the Caddy config.
