# 0004 Staging on Render, database on Neon

Status: Proposed, 2026-12-25 (SCRUM-14 T12, architecture §7 item 1). The host (Render) was chosen by the Product Owner on 2026-12-22. This ADR adds the database host and the deploy mechanism.

## Context
SCRUM-14 R13 asks for a deploy to staging after CI passes on `main`; R14 asks that a failed job blocks it. Production stays one VM with Docker Compose (architecture §3.7), so staging is a separate, free cloud setup. The design (§8 item 6) wants staging to run the same proxy image as production, so the Caddy config is tested before it ships. Staging is public, uses mock login and holds seed data only.

Facts checked on 2026-12-25 (sources below):
- Render free web services spin down after 15 minutes without inbound traffic and take about one minute to wake. Their local filesystem is lost on spin-down. [1]
- A workspace gets 750 free instance hours per calendar month. A sleeping service uses none. When they run out, every free web service is suspended until the next month. [1]
- A free Render Postgres database expires 30 days after it is created. After a 14-day grace period it is deleted with its data. [1]
- Free web services can send private network requests but cannot receive them. [1][2]
- A deploy hook is a secret URL. Adding `ref=<commit SHA>` deploys that commit; using it turns off the service's auto-deploy. [3]
- `PORT` defaults to 10000 on every web service and can be changed in the dashboard. [4]
- `RENDER_GIT_COMMIT` is set on every runtime, Docker included, at build time and at runtime. [4]
- Render regions: Oregon, Ohio, Virginia, Frankfurt, Singapore. [5]
- Neon Free: 100 projects, 1 GB storage and 100 CU-hours a month per project, no expiry. A compute scales to zero after 5 minutes idle and resumes in a few hundred milliseconds. [6][7]
- Neon supports `vector` (pgvector 0.8.7) and `pg_trgm` 1.6, the two extensions of migration 0001. [8]
- Neon has an AWS Singapore region, `aws-ap-southeast-1`. [9]

## Decision
- **Two free Render web services, Docker runtime, region Singapore**, both built from this repository:
  - `modhub-api-staging` from `backend/Dockerfile`. It applies the migrations, then serves on port 8000 (`PORT=8000`).
  - `modhub-staging` from `proxy/Dockerfile`, the same Caddy image as production, on port 8080 (`PORT=8080`). This is the staging URL.
  The Caddyfile turns the admin endpoint off (`admin off`), so the container listens on 8080 only. With the admin endpoint on, Render sent its health check to `127.0.0.1:2019` and the deploy failed with 403 "host not allowed" (found on the first deploy, 2026-12-25).
- **The proxy reaches the api over its public https URL** (`API_UPSTREAM=https://modhub-api-staging.onrender.com`), because a free service cannot receive private network traffic. Render routes by the Host header, so the Caddyfile sends `Host: {upstream_hostport}` to the upstream.
- **Database: Neon Free, region `aws-ap-southeast-1`, Postgres 17**, with the direct (not pooled) connection string, because the api runs Alembic migrations at start. Render Postgres was rejected because the free database is deleted after 30 days plus 14 days of grace, so staging would lose its data and its URL every month.
- **Deploys come from CI, not from Render.** Auto-deploy is off on both services. The CI job `deploy-staging` needs every other job and runs only on a push to `main`. It calls both deploy hooks with `ref=$GITHUB_SHA`, then waits up to 20 minutes until `/api/health` reports `version` equal to the commit and the proxy's `X-App-Version` header shows the same commit. The URL goes to the job summary.
- **Version:** the api reads `APP_VERSION` and falls back to `RENDER_GIT_COMMIT`; Caddy sets `X-App-Version` from `RENDER_GIT_COMMIT`. Locally both say `dev`.
- **Secrets:** the deploy hook URLs live in the GitHub `staging` environment (`RENDER_DEPLOY_HOOK_API`, `RENDER_DEPLOY_HOOK_PROXY`), the database URL lives only in Render. The staging URL is the environment variable `STAGING_URL`.

## Consequences
- Staging tests the same two images as the local stack and production, Caddy config included.
- The first request after 15 idle minutes waits about a minute per sleeping service, possibly two minutes when both sleep. The deploy job waits long enough for that.
- Two services share 750 free hours a month. That is enough while staging sleeps most of the day, but a service kept awake all month would use them all and suspend both.
- The api is also reachable directly at its own `onrender.com` URL, without Caddy. Staging is public anyway, so this exposes nothing new.
- The Neon database keeps its data between deploys. A schema change that cannot be applied over the old data needs a manual reset of the staging database.
- A deploy hook with `ref` deploys only a commit that exists in the linked repository. A force-pushed `main` would make the hook answer 404.

## Alternatives considered
- **Render Postgres Free:** rejected, it expires after 30 days (see above).
- **Render static site with a rewrite to the api** (design §8 item 6): rejected for now, it would not test the Caddy config. It stays the fallback if two sleeping services start too slowly.
- **Render auto-deploy with "after CI checks pass":** not used. The design puts the deploy in CI, so R14 is visible as a skipped `deploy-staging` job on the run page.
- **Render API with an API key instead of deploy hooks:** more permissions and a service id per service for the same result.

## Not verified
- That `RENDER_GIT_COMMIT` holds the full 40-character SHA, as the deploy job compares it with `$GITHUB_SHA`. The first run on `main` shows it; if it is short, the comparison changes in a follow-up.
- Render Postgres features beyond its expiry, because it is not used.

## Sources (read 2026-12-25)
1. Render, "Deploy for Free": https://render.com/docs/free
2. Render, "Private Network": https://render.com/docs/private-network
3. Render, "Deploy Hooks": https://render.com/docs/deploy-hooks
4. Render, "Default Environment Variables": https://render.com/docs/environment-variables
5. Render, "Regions": https://render.com/docs/regions
6. Neon, "Neon plans": https://neon.com/docs/introduction/plans
7. Neon, "Configuring Scale to Zero": https://neon.com/docs/guides/scale-to-zero-guide
8. Neon, "Postgres extensions": https://neon.com/docs/extensions/pg-extensions
9. Neon, "Regions": https://neon.com/docs/introduction/regions
