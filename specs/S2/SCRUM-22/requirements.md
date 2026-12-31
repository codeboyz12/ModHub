# SCRUM-22 [S2] สร้าง embedding ของวิชาและเก็บใน vector index เพื่อเตรียมทำ semantic search
Source: Jira SCRUM-22, read 2027-01-01, sprint S2 — รีวิว + Wish list (2027-01-18 → 2027-02-14)
Parent epic: SCRUM-7 Search / Filter
Also read: ADR 0006 (the model `intfloat/multilingual-e5-small`, 384 dimensions, cosine distance, and the text to embed), `docs/erd.md` → course_embeddings (proposed), and `docs/architecture.md` §4 "Daily jobs", which says course embeddings are never computed inside a user request.

## Acceptance criteria (as written)
- AC1: สร้าง embedding ได้ตอน import / create / update วิชา
- AC2: มี vector column + similarity index

## Subtasks (as written)
- SRCH-07 (SCRUM-68) · Generate course embeddings (on import / create / update) — Backend. Note: needs an embedding model that supports Thai (answered by ADR 0006)
- SRCH-10 (SCRUM-71) · Add vector column + similarity index for embeddings — Database

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | THE SYSTEM SHALL keep, for each course, one embedding of its Thai name, English name and description, made with the model named in ADR 0006, together with the name of that model. | AC1, AC2, SRCH-07, SRCH-10, ADR 0006 |
| R2 | WHEN courses are imported and a course is new, or its Thai name, English name or description changed, THE SYSTEM SHALL make a new embedding for that course. `[pending Q1]` | AC1, SRCH-07 |
| R3 | WHEN a course is created or updated by any other path, including the instructor pages of SCRUM-33 (S3), THE SYSTEM SHALL make a new embedding for it within the agreed time. `[pending Q1]` | AC1, SRCH-07 |
| R4 | WHEN a course is imported or updated and none of its embedded text changed, THE SYSTEM SHALL keep its embedding and not compute it again. | AC1, SRCH-07, `docs/erd.md` (`source_hash`) |
| R5 | THE SYSTEM SHALL never make a course embedding while a user's request waits for it. | AC1, `docs/architecture.md` §4 |
| R6 | WHEN this story is first deployed, or the configured model changes, THE SYSTEM SHALL make embeddings for every course that has none, or has one from another model. | AC1, ADR 0006 (changing the model) |
| R7 | IF making the embedding of a course fails, THEN THE SYSTEM SHALL still save the course, keep it findable by keyword search, log the course id, and try again on the next run. | AC1, SRCH-07 |
| R8 | THE SYSTEM SHALL keep a similarity index on the embeddings, so that the 20 courses nearest to a given vector by cosine distance are found within the agreed time. `[pending Q2]` | AC2, SRCH-10 |
| R9 | WHEN a course is deleted, THE SYSTEM SHALL delete its embedding. | SRCH-10, `docs/erd.md` (on delete cascade) |
| R10 | THE SYSTEM SHALL not change what keyword search returns, or how fast it answers. | SCRUM-21 R2, R13 |

## Open questions
### Q1 When an embedding is made
Gap: AC1 says "ตอน import / create / update" but architecture §4 says course embeddings are made by a scheduled job, never inside a request. In S2 the only way to change courses is the import command (`python -m app.sync`, `python -m app.seed`). Create and update arrive with SCRUM-33 in S3. The planned `scheduler` container (SCRUM-14 decision: one container for the daily jobs) does not exist yet.
Options: (a) the import command embeds the courses it changed, right after it commits; changes made through the API in S3 mark the course as stale and a job embeds it within 15 minutes; (b) every embedding is made by the daily job, so a new course waits up to a day for semantic search; (c) the import and every API change embed in the same step, before they answer.
Suggested default: (a), because import is a command, not a user request, so it may take the time, and the 15-minute job can wait for S3, when the first API change exists. (c) breaks architecture §4.
Blocks: R2, R3.

### Q2 How fast the similarity lookup must be
Gap: AC2 asks for an index but gives no number.
Options: (a) the 20 nearest courses among 5,000 in under 50 ms at p95, so a semantic search still fits the 300 ms of SCRUM-21 R13 with the 15 ms of embedding the query (ADR 0006); (b) no number in S2; SCRUM-23 sets one; (c) under 300 ms for the whole lookup.
Suggested default: (a), because it leaves room for the rest of SCRUM-23's search inside the 300 ms that S1 already promises.
Blocks: R8.

### Q3 Where the model runs on staging
Gap: ADR 0006 says the model and PyTorch need about 0.9 GB, and staging runs on Render's free web service (ADR 0004), which may not have that memory. ADR 0006 leaves this check to SCRUM-22.
Options: (a) staging makes no embeddings in S2: the embeddings are made by the import run that seeds staging (the same way the demo courses reach Neon today), and the api image does not load the model; (b) move staging's api to a paid plan with more memory; (c) use a smaller runtime (ONNX, int8) so the model fits (a new dependency, Ask first).
Suggested default: (a), because S2 only stores embeddings and nothing in S2 reads them in a request; the question comes back with SCRUM-23, when the api must embed the student's query.
Blocks: R2 and R6 on staging.

### Q4 The package that runs the model
Gap: Running the model needs a new dependency (sentence-transformers with PyTorch, or an ONNX runtime). Adding a dependency is an Ask-first item in AGENTS.md.
Options: (a) sentence-transformers with PyTorch, as in the ADR 0006 spike; (b) ONNX runtime with an exported e5-small; (c) decide at Gate 2 after measuring both.
Suggested default: (c), because the choice changes the image size and memory but not the behaviour in this spec.
Blocks: none at Gate 1; it blocks Gate 2.

## Dependencies
- ADR 0006 (S1, done): the model, the vector size, cosine distance, and the text to embed (`name_th`, `name_en` and `detail`, as `passage: <text>`).
- SCRUM-19 (S1, done): the courses and the import command whose changes trigger an embedding.
- SCRUM-14 decision on the scheduler: a dedicated `scheduler` container runs the daily jobs; it is not built yet.
- `course_embeddings` is a new table: a schema change, Ask first, in this story's migration.
- SCRUM-23 (S3) reads these embeddings for semantic search and embeds the student's query inside the request (ADR 0006).
- SCRUM-33 (S3) adds create and update through the API (R3).
- SCRUM-150: when the registrar's real course texts arrive, ADR 0006 asks for the model comparison to run again before SCRUM-23 ships.

## Out of scope
- Semantic search itself, and `mode=semantic` returning results instead of `501` (SCRUM-23, S3).
- Merging keyword and semantic results (SCRUM-24, backlog).
- Embedding the student's query (SCRUM-23).
- Choosing another model (ADR 0006).
