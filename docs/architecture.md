# SE Platform Architecture

Context for coding agents and new team members. Source: the team's architecture diagram (`docs/architecture.png`) and the Jira backlog of project `SCRUM`.
Items marked **Open** are not decided. Do not decide them in code; raise them as questions.

## 1. Product

A course search platform for the elective courses of each department, opened by the department's own instructors.
- **Students** search and filter courses, read course details and reviews, save courses to a wishlist, plan a timetable, and write anonymous reviews.
- **Instructors** manage their courses, post promotions, and see aggregate interest and anonymous reviews for their courses.
- **Admins** import course data and moderate reviews.

Scope (team decision, 2026-12-23):
- **Out:** General Education (GenEd) and Language (LNG) courses. After talking with the registrar, the team found GenEd complicated to handle, and GenEd and LNG offer few real electives.
- **Pilot:** the Mathematics department. Other departments follow only if the pilot goes ahead.
- **Visibility:** a student sees the courses they can register for. If the real data for this is not available, mock data is used. How it is stored and applied is open (§7).

## 2. System at a glance

```
Browser (student, instructor)
   │ HTTPS
   ▼
Proxy: Caddy, port 443                     (ADR 0003)
   │ serves the React static build
   │ forwards /api/* to FastAPI
   ▼
Frontend (React)  ── REST / JSON via /api ──►  Backend API (FastAPI)
                                                 │  SQL through SQLAlchemy, promo image files
                                                 ▼
                                   PostgreSQL + pgvector     Promo images volume

Backend ── SSO login ──► KMUTT SSO              (Open: OIDC, SAML or CAS)
Backend ── daily sync ─► Registrar API or CSV   (Open: which source)
```

## 3. Components

### 3.1 Edge proxy
- Caddy on port 443 (ADR 0003). On a laptop and in CI it serves plain HTTP on port 8080 (`docker compose up -d`).
- Terminates TLS, serves the built React files, forwards `/api/*` to FastAPI.

### 3.2 Frontend
- React 19, Vite, TypeScript, TanStack Router, TanStack Query.
- Static build, no server side rendering.
- Five feature areas, each a folder in `frontend/src/features/`:

| Feature | Folder | What it shows |
|---|---|---|
| Search and filter | `search` | Search bar, filter chips for department, day and time (several choices each), result list of course cards |
| Course detail | `course_detail` | Course information, promotion posts, reviews and average rating |
| Wishlist | `wishlist` | Saved courses and basic stats |
| Timetable simulator | `timetable` | Weekly grid, time conflicts, Plan A and Plan B. Drawn in the browser only: nothing is saved |
| Instructor studio | `instructor_studio` | Add and edit courses, post promotions, view feedback |

### 3.3 Backend API
- FastAPI on Python 3.12, SQLAlchemy 2 (sync) with psycopg 3, Alembic migrations. Why: `docs/adr/0001-application-stack.md`.
- The API contract is `docs/api/openapi.yaml`. Frontend and backend both follow it.
- Endpoints, grouped as in the diagram (all reached through `/api`):

| Group | Endpoint | Purpose | Backend feature |
|---|---|---|---|
| Student | `/courses/search` | Hybrid search: keyword plus semantic | `search` |
| Student | `/wishlist` | Save and remove courses | `wishlist` |
| Student | `/courses/{id}/reviews` | Read and write reviews | `reviews` |
| Instructor | `/instructor/courses` | Courses the instructor manages | `instructor` |
| Instructor | `/promo` | Promotion posts with images | `instructor` |
| Instructor | `/feedback/wishlist` | Wishlist counts, **aggregate only** | `instructor` |
| Instructor | `/feedback/reviews` | Reviews, **anonymous only** | `instructor` |
| Platform | `/auth/*` | Login, logout, current user and role | `auth` |
| Platform | `/courses/{id}` | Course detail | `courses` |
| Platform | `/sync/registrar` | Pull course data from the registrar | `sync` |
| Platform | `/admin/import` | Import course data from a file | `admin` |

### 3.4 Shared services (`backend/app/shared/`)

| Service | File | Role |
|---|---|---|
| Embedding model | `embedding.py` | `intfloat/multilingual-e5-small` on CPU, 384 dimensions (ADR 0006). Embeds the course texts for the daily job and the query of a semantic search |
| Thai text | `thai_text.py` | Normalises Thai text (zero-width characters, NFC, SARA AM, spaces) for the course import and keyword search. No PyThaiNLP in Sprint 1 (SCRUM-21 design §8) |
| Review guard | `review_guard.py` | Profanity filter (Thai and English) and passed course check |
| Scheduler | `scheduler.py` | Daily jobs: registrar sync and embedding generation |

Plus `config.py` (settings from environment variables), `db.py` (database session), `errors.py` (domain errors and the RFC 9457 problem documents of every error response), `validation.py` (shared request-parameter types and the conversion of invalid input to `invalid_params`) and `request_log.py` (one JSON log line per request with a server-made request id, never the query string or any user data).

### 3.5 Data layer
- One PostgreSQL database with the pgvector and pg_trgm extensions, one volume.
- Main tables: users, courses, sections, course_programmes, wishlists, reviews, promos, course_embeddings. Columns, keys and owning stories: `docs/erd.md`.
- No table stores timetable plans: the timetable simulator draws them in the browser and saves nothing.
- Embeddings live in `course_embeddings`, one row per course, with an HNSW index for semantic search. They are kept apart from `courses`, so the daily sync and the embedding job never write the same rows.
- B-tree indexes for filters, trigram (pg_trgm) indexes for keyword search.
- The backend connects with JIT off (`-c jit=off` in `shared/db.py`). With JIT on, a search with many words spent seconds compiling a query that runs in milliseconds (SCRUM-21 R13).
- Reviews store `student_id` internally and never expose it.
- Wishlists have a unique (student_id, course_id) pair.
- Promo images: a Docker volume now, MinIO or S3 later.
- Backup: nightly `pg_dump`, stored off the machine.

### 3.6 External systems
- **KMUTT SSO:** real login. **Open:** protocol (OIDC, SAML or CAS) and approval time. Until approved, mock login with test accounts (student, instructor, admin) uses the same contract, so it can be swapped later.
- **Registrar:** course and section data, synced daily. **Open:** API access or CSV export. CSV import is the fallback.

### 3.7 Deployment
- One VM running Docker Compose with three containers: proxy, api, db.
- CI/CD: GitHub Actions builds, tests and deploys to the VM over SSH.
- Staging (ADR 0004): the same api and proxy images as two free Render web services, with the database on Neon. After every CI job passes on `main`, the job `deploy-staging` triggers both deploys and waits until staging serves the new commit.

## 4. Key flows

**Search (Sprint 1 keyword, Sprint 3 semantic)**
1. The search feature calls `GET /api/courses/search` with keyword and filters.
2. `search/service.py` validates the query and builds filters.
3. `search/repository.py` runs keyword matching and, from Sprint 3, vector similarity (pgvector), then merges the results. In Sprint 1 keyword matching is a case-insensitive substring match on the code, the Thai and English names and the instructor name, after `thai_text.py` normalises the query. It needs no word splitting, so there is no PyThaiNLP (SCRUM-21 design §8). The trigram indexes speed it up.
4. Results return as course cards. The frontend shows loading, empty and error states.

**Login**
1. `/api/auth/*` signs the user in (mock accounts now, KMUTT SSO later) and returns the role.
2. Role checks run in a FastAPI dependency before any instructor, feedback or admin endpoint.

**Review**
1. A logged in student posts a review (one per course; can edit or delete their own).
2. The review guard checks profanity and, where data exists, whether the student passed the course.
3. Reviews show on the course page with the average rating. Other students and instructors never see the author.

**Daily jobs**
1. The scheduler pulls registrar data (API or CSV) and updates courses and sections.
2. It generates embeddings for new or changed courses. Course embeddings are never computed inside a user request. Only the query of a semantic search is embedded in the request, so the api process holds the model (ADR 0006).

## 5. Rules that follow from this architecture

- Inside a backend feature: `api.py` → `service.py` → `repository.py`. SQL only in repositories.
- Features import each other only through `__init__.py` (backend) or `index.ts` (frontend). `shared/` imports no feature.
- The frontend reaches the backend only through endpoints in `docs/api/openapi.yaml`, through one API client and TanStack Query hooks.
- No API response contains `student_id` or any student identity. `/feedback/*` returns aggregates or anonymous text only.
- Database schema changes only through Alembic migrations, and only after a person approves.
- Settings come from environment variables through `shared/config.py`.

## 6. Feature to Jira map

| Epic | Stories | Sprint |
|---|---|---|
| Foundation and QA | SCRUM-14 (ERD, contract, scaffold, CI), SCRUM-15 (user acceptance testing) | 1, 4 |
| Auth and roles | SCRUM-16 (mock login), SCRUM-17 (SSO request), SCRUM-18 (real SSO) | 1, 2, 3 |
| Course data | SCRUM-19 (course data and detail), SCRUM-20 (instructor link, passed courses) | 1, 3 |
| Search and filter | SCRUM-21 (keyword search and filters), SCRUM-22 (embeddings), SCRUM-23 (semantic search) | 1, 2, 3 |
| Wishlist | SCRUM-25 (table), SCRUM-26 (save and view) | 1, 2 |
| Timetable simulator | SCRUM-27 (weekly grid, conflicts, drawn in the browser), SCRUM-28 (auto fill required courses) | 3, 4 |
| Review | SCRUM-30 (table), SCRUM-31 (write and read reviews), SCRUM-32 (passed course only) | 1, 2, 3 |
| Instructor course upload | SCRUM-33 | 3 |
| Promotion posts | SCRUM-34 | 4 |
| Feedback | SCRUM-35 (wishlist count), SCRUM-36 (instructor feedback page) | 2, 4 |

## 7. Open decisions

Do not decide these in code. Ask, then record the answer in `docs/adr/`.

1. **Staging:** answered: Render web services with a Neon database (ADR 0004).
2. **Scheduler:** how daily jobs avoid running more than once when the API runs several workers.
3. **Embedding load:** where embedding generation runs so it never slows user requests.
4. **Promo image backup:** `pg_dump` covers only the database, not the images volume.
5. **Proxy:** answered: Caddy (ADR 0003).
6. **SSO protocol:** OIDC, SAML or CAS.
7. **Passed course data:** whether the registrar provides it. Without it, the passed course check (SCRUM-32) is dropped.
8. **Eligible courses:** answered: a programme per student and a list of open programmes per course, with mock data. Search shows a signed-in student only the courses open to their programme; course detail and visitors see every course (ADR 0005).
