---
name: spec-design
description: Turn an approved specs/S<n>/KEY/requirements.md into design.md and tasks.md for Gate 2, so every requirement is designed, tested and split into small pull requests.
argument-hint: "[story-key]"
disable-model-invocation: true
---

# Spec design (Gate 2 draft)

Input: the story key the user gave with the command, for example SCRUM-21. If no key was given, ask for one before doing anything else.

Find the story's folder `specs/S<n>/<KEY>/` (look in `specs/S*/<KEY>/`). Turn its `requirements.md` into `design.md` and `tasks.md` in the same folder. The design must respect the architecture in `AGENTS.md`, and every task must be small enough to become one reviewable pull request.

Do not write application code in this step.

## 1. Check before starting

Stop and report instead of designing when:
- `specs/S*/<KEY>/requirements.md` does not exist, or the story has a folder in more than one sprint.
- An open question that blocks a requirement has no answer. List the blocking questions.
- A requirement conflicts with an architecture rule in `AGENTS.md`.

Read first:
- `AGENTS.md` and the nested `backend/AGENTS.md`, `frontend/AGENTS.md`, `tests/AGENTS.md` for the areas involved
- `docs/api/openapi.yaml`, the contract every feature shares
- Relevant decision records in `docs/adr/`
- The existing code in the feature folders you will touch, under `backend/app/<feature>/` and `frontend/src/features/<feature>/`

Reuse what exists before adding anything new.

## 2. Write design.md

Sections, in this order, each short:

1. **Approach**: two to four sentences on the chosen solution.
2. **Changes by layer**: for each folder touched, the files and what changes. Inside a backend feature the flow is api, then service, then repository. Features import each other only through `__init__.py`, and `shared/` imports no feature.
3. **Contract**: every endpoint added or changed, with parameters, responses and error codes. The change to `docs/api/openapi.yaml` goes in the first task.
4. **Data**: new fields, tables or indexes. A migration is an Ask first item: flag it for the person.
5. **Errors**: each IF THEN requirement mapped to its response.
6. **Security and privacy**: role checks for student, instructor and admin; data that must never be returned or logged. No response may contain `student_id`.
7. **Tests by requirement**: every requirement ID with at least one test and its level (unit, integration, component). Acceptance tests in `tests/acceptance/<KEY>/` belong to the tester; list them only as a reminder.
8. **Alternatives considered**: at least one, with the reason it was rejected.
9. **Risks and open items**: anything still uncertain.

Keep it to what a reviewer needs to approve the shape of the change. No pseudo code longer than a few lines.

## 3. Write tasks.md

Rules for splitting:
- One task becomes one pull request of about 300 changed lines or fewer, excluding tests and generated files.
- The contract task comes first, so backend, frontend and tester can work in parallel after it merges.
- Separate refactoring from behaviour change.
- Split by layer or by a thin vertical slice. Never one task for a whole feature.
- Size S or M only. Anything L gets split again.
- Every task names one role: backend or frontend.
- Every task names the Jira subtask it delivers, by key, from the Subtasks list in requirements.md. Several tasks may share one subtask. If no subtask fits, say so in your reply; do not create one. Agents move subtask status from this mapping (see `AGENTS.md`, Jira).
- `Needs` lists the tasks that must be merged before this one starts, and only the direct ones. Write `T2` for a task of this story and `SCRUM-14/T5` for a task of another story. Name exact tasks, never a whole story or a Jira subtask, so anyone can tell which tasks can start.
- Point to another story's task only when that story's tasks.md is on `main`. Until then write `<KEY>/?` with what you need, for example `Needs SCRUM-19/? (courses table)`, and replace it once that tasks.md merges.
- Once tasks.md is on `main`, never renumber or reuse a task id: other stories point to it. Add new tasks at the end, and mark a dropped task `[-]` with the reason.

Format:

```
# Tasks: <KEY>

[ ] T1  <imperative title>
        Covers R1 R2   Role backend   Size S   Jira SCRUM-62
        Done when <verifiable condition>
[ ] T2  <title>
        Covers R3      Role frontend  Size M   Needs T1 SCRUM-14/T8   Jira SCRUM-63
        Done when <verifiable condition>

Parallel after T1: T2, T3
Acceptance tests for R1 to Rn: tester, in tests/acceptance/<KEY>/
```

"Done when" must be something a reviewer can check: a named test passes, an endpoint returns a given response, a component renders a given state.

Branch names follow `feat/<KEY>/<task id>`, for example `feat/SCRUM-21/T3`.

## 4. Coverage check

Before handing over, show this table in your reply, not in the files:

| Requirement | Design section | Test | Task |
|---|---|---|---|

- [ ] Every requirement appears in the design, has at least one test and at least one task
- [ ] Every task covers at least one requirement, or is labelled as setup or refactor
- [ ] No task is larger than M, and dependencies form no cycle
- [ ] Every `Needs` on another story names a task in that story's tasks.md on `main`, or is written `<KEY>/?` with what is needed
- [ ] Every Ask first item (migration, new dependency, contract change) is flagged
- [ ] The design follows every architecture rule in `AGENTS.md`

Then tell the person who must approve at Gate 2: the backend owner, the frontend owner and the tester, and which sections each should read first. The specification pull request that holds design.md and tasks.md is the Gate 2 approval: merging it approves the design.
