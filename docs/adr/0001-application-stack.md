# 0001 Application stack

Status: Accepted, 2026-12-22 (SCRUM-14 Q1 and Q2)

## Context
SCRUM-14 needs a stack before any code: the backend scaffold (T4), the frontend scaffold (T8) and CI (T10) all depend on it. `docs/architecture.md` already describes FastAPI, React and PostgreSQL with pgvector. The embedding work (SCRUM-22, SCRUM-23) runs a Thai-capable model on CPU, which is easiest in Python. The team works in a monorepo on GitHub, and the product runs on one VM with Docker Compose.

## Decision
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2 in sync mode with the psycopg 3 driver, Alembic for migrations, pydantic-settings for configuration. Packages with uv only (`uv.lock` committed). Lint and format with ruff, tests with pytest.
- **Frontend:** React 19, Vite (static build, no server-side rendering), TypeScript, TanStack Router and TanStack Query. Packages with npm only (`package-lock.json` committed), Node 24 LTS.
- **Database:** PostgreSQL 17 with the `vector` (pgvector) and `pg_trgm` extensions.
- **Contract:** design-first. `docs/api/openapi.yaml` is written before the code. The frontend generates its types from it, and backend tests check that every route is in it.
- **CI:** GitHub Actions.
- Exact library versions live in the lock files, not here.

## Consequences
- One language for the API and the embedding model, so embeddings can share code with the backend and run in the scheduler container.
- Sync SQLAlchemy keeps handlers simple. FastAPI runs sync handlers in a thread pool, which is enough for this load. Heavy CPU work never runs in a request.
- Python 3.12 is supported by the machine-learning libraries the embedding work needs. Moving to a newer Python is a lock-file change later.
- Node 20 reached end of life in April 2026, so the frontend starts on Node 24.
- Two package managers, one per side, as `AGENTS.md` requires.

## Alternatives considered
- **Next.js for the frontend:** server-side rendering is not needed for a course search behind one proxy, and it would add a Node server to deploy.
- **NestJS or Spring Boot for the backend:** the embedding work would then need a second language or a separate Python service.
- **Async SQLAlchemy:** more complex code and tests for no measured need. Revisit if load tests show the thread pool is a bottleneck.
- **Code-first contract (FastAPI generates OpenAPI):** the frontend would wait for backend code. See SCRUM-14 design §8.
