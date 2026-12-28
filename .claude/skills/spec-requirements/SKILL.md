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
