#!/usr/bin/env bash
# Creates the spec-requirements and spec-design skills for every agent, as plain copies (no symlinks):
#   .agents/skills/  read by Codex, Antigravity and other Agent Skills tools
#   .claude/skills/  read by Claude Code
# The .claude copy is copied from the .agents copy. Edit the text in this script and rerun with FORCE=1 to update both.
# Run from the repository root. Existing files are kept unless you run: FORCE=1 bash setup_spec_skills.sh
set -euo pipefail

if [ ! -d .git ]; then
  echo "Run this from the repository root (no .git folder here)." >&2
  exit 1
fi

write() { # write <path>: content comes from stdin
  if [ -f "$1" ] && [ "${FORCE:-0}" != "1" ]; then
    echo "kept     $1 (already exists)"
    cat > /dev/null
  else
    cat > "$1"
    echo "written  $1"
  fi
}

# Remove symlinks left by an earlier version of this script; real folders are kept.
for s in spec-requirements spec-design; do
  if [ -L ".claude/skills/$s" ]; then rm ".claude/skills/$s"; echo "removed  .claude/skills/$s (old symlink)"; fi
done

mkdir -p .agents/skills/spec-requirements/agents .agents/skills/spec-design/agents \
  .claude/skills/spec-requirements .claude/skills/spec-design

# ---------------------------------------------------------------- spec-requirements
write .agents/skills/spec-requirements/SKILL.md <<'EOF'
---
name: spec-requirements
description: Draft specs/S<n>/KEY/requirements.md from a Jira story in project SCRUM. Writes EARS requirements and turns every gap into an open question for Gate 1.
argument-hint: "[story-key]"
disable-model-invocation: true
---

# Spec requirements (Gate 1 draft)

Input: the story key the user gave with the command, for example SCRUM-21. If no key was given, ask for one before doing anything else.

Turn one Jira story into `specs/S<n>/<KEY>/requirements.md`: numbered requirements in EARS, plus an explicit list of open questions. The goal is not to fill gaps. The goal is to make every gap visible so a person decides it.

Never write design or code in this step. Never edit the Jira story, its acceptance criteria or its status.

## 1. Gather the input

- Read the story from Jira through the Atlassian MCP tools. Site `chanutsunatho.atlassian.net`, project `SCRUM`.
- Ask for the full description. In this project the acceptance criteria sit in the description under **Acceptance criteria**, and a compact view can hide them.
- Read the parent epic and any linked issues. Note the sprint the story belongs to.
- Pick the folder. If `specs/S*/<KEY>/` already exists, use it, even if the story has moved to another sprint. Otherwise use `specs/S<n>/<KEY>/`, where `[S<n>]` starts the story's summary. If the summary has no `[S<n>]`, stop and ask which sprint before writing anything.
- Search the backlog for related stories (same epic, same nouns, story keys mentioned in the description) to find dependencies, especially work planned for a later sprint.
- Read `AGENTS.md`, `docs/api/openapi.yaml` and the existing specs in `specs/S*/` so you reuse terms the project already uses.
- Record the source: story key, summary, and each acceptance criterion as written (label them AC1, AC2 and onward).

## 2. Write each requirement in EARS

One behaviour per requirement. Number them R1, R2 and onward. Use exactly one pattern, or combine them in the order WHERE, WHILE, WHEN or IF.

| Pattern | Template |
|---|---|
| Ubiquitous | THE SYSTEM SHALL <response> |
| Event | WHEN <trigger>, THE SYSTEM SHALL <response> |
| State | WHILE <state>, THE SYSTEM SHALL <response> |
| Optional feature | WHERE <feature is present>, THE SYSTEM SHALL <response> |
| Unwanted behaviour | IF <condition>, THEN THE SYSTEM SHALL <response> |

Rules:
- The response must be observable from outside: what the user sees, what the API returns, what is stored. No table names, frameworks or classes.
- Replace vague words (fast, easy, appropriate, user friendly, etc., and/or, support) with a measurable statement, or raise a question.
- Every acceptance criterion maps to at least one requirement.
- A spike or research item in the acceptance criteria (for example choosing a model) is not a requirement. List it under Out of scope with a note that its output is a decision record in `docs/adr/`.
- If a requirement depends on an unanswered question, write your best reading and tag it `[pending Q<n>]`. Never present an assumption as settled.

## 3. Hunt for gaps

Try to fill every slot of every EARS sentence. A slot you cannot fill from the source is a question. Then walk this checklist for the story as a whole:

- **Triggers and states**: what starts the behaviour, and in which states it applies or does not.
- **Unwanted behaviour**: invalid input, empty results, missing data, duplicates, limits, timeouts, concurrent edits.
- **Roles**: student, instructor and admin. Who may do it, who may not, what an unauthorised user sees.
- **Data definitions**: formats, ranges, units, time and day formats, Thai and English text, sorting.
- **Privacy**: student identity is never returned by any API (see SCRUM-30 and SCRUM-36). Check whether the story touches student data.
- **Non functional**: response time, volume, accessibility, only where a number matters.
- **Scope**: what is explicitly out of scope; conflicts between acceptance criteria.
- **Dependencies**: data or features owned by another story or a later sprint.

Each question must state: the gap, two or three concrete options, the option you would default to and why, and which requirements it blocks. Ask only what changes behaviour. Do not ask about implementation.

## 4. Output

Write `specs/S<n>/<KEY>/requirements.md`:

```
# <KEY> <story summary>
Source: Jira <KEY>, read <date>, sprint <sprint name>

## Requirements
| ID | Requirement (EARS) | From |
|---|---|---|
| R1 | WHEN ..., THE SYSTEM SHALL ... | AC1 |

## Open questions
### Q1 <short title>
Gap: ...
Options: (a) ... (b) ...
Suggested default: (a), because ...
Blocks: R2, R3

## Dependencies
* <KEY>: what is needed and in which sprint it is planned

## Out of scope
* ...
```

## 5. Check before handing over

- [ ] Every acceptance criterion is traced to a requirement or listed as out of scope
- [ ] Every requirement uses one EARS pattern and describes observable behaviour
- [ ] Every requirement could become one acceptance test as written
- [ ] At least one IF THEN requirement covers errors or invalid input, or a question explains why none is needed
- [ ] Every assumption is either a question or tagged `[pending Q<n>]`
- [ ] No design, table names or code

Then summarise for the person: the number of requirements, the blocking questions and the dependencies. Offer to post the open questions as a comment on the Jira story. Show the exact comment text and post it only after they confirm.

Gate 1 is passed when the Product Owner, a developer and the tester agree, and the Product Owner adds the ready label in Jira. You never add the label yourself.
EOF

write .agents/skills/spec-requirements/agents/openai.yaml <<'EOF'
interface:
  display_name: "Spec requirements"
policy:
  allow_implicit_invocation: false
EOF

# ---------------------------------------------------------------- spec-design
write .agents/skills/spec-design/SKILL.md <<'EOF'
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
EOF

write .agents/skills/spec-design/agents/openai.yaml <<'EOF'
interface:
  display_name: "Spec design"
policy:
  allow_implicit_invocation: false
EOF

# ---------------------------------------------------------------- write both copies
# Claude Code reads only .claude/skills, so copy the same SKILL.md files there.
for s in spec-requirements spec-design; do
  write ".claude/skills/$s/SKILL.md" < ".agents/skills/$s/SKILL.md"
done

# ---------------------------------------------------------------- check the copies match
for s in spec-requirements spec-design; do
  if cmp -s ".agents/skills/$s/SKILL.md" ".claude/skills/$s/SKILL.md"; then
    echo "same     $s in both folders"
  else
    echo "DIFFERENT $s: the two copies do not match. Rerun with FORCE=1 to overwrite both." >&2
  fi
done

echo "Done. Commit .agents/skills and .claude/skills together."
