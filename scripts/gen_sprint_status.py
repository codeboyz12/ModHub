#!/usr/bin/env python3
"""Regenerate the sprint status page s<N>.html from Jira data.

The pages live on the `sprint-status` branch, which GitHub Pages serves.
AGENTS.md says when and how to update them.

Usage, from data an agent read through the Atlassian MCP (no token needed):
  python3 scripts/gen_sprint_status.py 1 --from-json s1.json --out <folder>

Usage, straight from the Jira API:
  export JIRA_EMAIL="you@kmutt.ac.th"
  export JIRA_API_TOKEN="<token from id.atlassian.com>"
  python3 scripts/gen_sprint_status.py 1 --out <folder>

The JSON file holds the sprint and every story and subtask in it. "depends"
is the "Depends on:" line of the subtask description, or "" when it has none:
  {"sprint": {"name": "S1 — ...", "startDate": "2026-12-21", "endDate": "2027-01-18"},
   "issues": [
     {"key": "SCRUM-14", "type": "Story", "summary": "...", "status": "In Progress"},
     {"key": "SCRUM-38", "type": "Subtask", "parent": "SCRUM-14",
      "summary": "FND-02 · ...", "status": "In Review", "depends": "FND-01"}]}

The page parses each subtask's "Depends on: TAG-01, TAG-02" line to draw the
dependency graph. Stdlib only — no pip install needed.
"""
from __future__ import annotations

import argparse
import base64
import datetime as _dt
import html
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

SITE = "chanutsunatho.atlassian.net"
PROJECT = "SCRUM"

STATUS_CLASS = {
    "To Do": "todo",
    "Open": "todo",
    "Backlog": "todo",
    "In Progress": "progress",
    "In Review": "review",
    "Code Review": "review",
    "Done": "done",
    "Closed": "done",
    "Blocked": "blocked",
}
STATUS_LABEL = {k: k for k in STATUS_CLASS}

DEPENDS_RE = re.compile(r"Depends on:\s*([^\n\r]+)", re.IGNORECASE)
TAG_RE = re.compile(r"\b([A-Z]{2,5}-\d{1,3})\b")
LEADING_TAG_RE = re.compile(r"^\s*([A-Z]{2,5}-\d{1,3})\b")


def _auth_header() -> str:
    email = os.environ.get("JIRA_EMAIL")
    token = os.environ.get("JIRA_API_TOKEN")
    if not email or not token:
        sys.exit("Set JIRA_EMAIL and JIRA_API_TOKEN environment variables.")
    raw = f"{email}:{token}".encode()
    return "Basic " + base64.b64encode(raw).decode()


def _get(path: str, params: dict | None = None) -> dict:
    url = f"https://{SITE}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Authorization": _auth_header(),
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"Jira HTTP {e.code} on {url}: {e.read().decode()[:400]}")


def _find_board_id() -> int:
    data = _get("/rest/agile/1.0/board", {"projectKeyOrId": PROJECT})
    boards = data.get("values", [])
    if not boards:
        sys.exit(f"No agile board for project {PROJECT}.")
    return boards[0]["id"]


def _find_sprint(board_id: int, n: int) -> dict:
    start = 0
    prefix = f"S{n}"
    while True:
        data = _get(f"/rest/agile/1.0/board/{board_id}/sprint", {
            "startAt": start,
            "maxResults": 50,
            "state": "active,future,closed",
        })
        for sp in data.get("values", []):
            name = sp.get("name", "")
            if name.startswith(prefix + " ") or name == prefix or name.startswith(prefix + "-") or name.startswith(prefix + "."):
                return sp
        if data.get("isLast", True):
            break
        start += len(data.get("values", []))
    sys.exit(f"No sprint whose name starts with {prefix!r} on board {board_id}.")


def _adf_to_text(node) -> str:
    """Minimal Atlassian Document Format → plain text."""
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return "\n".join(_adf_to_text(c) for c in node)
    if not isinstance(node, dict):
        return ""
    t = node.get("type")
    if t == "text":
        return node.get("text", "")
    if t in ("paragraph", "heading", "listItem", "bulletList", "orderedList", "doc"):
        inner = "\n".join(_adf_to_text(c) for c in node.get("content", []))
        return inner
    if t == "hardBreak":
        return "\n"
    return "\n".join(_adf_to_text(c) for c in node.get("content", []))


def _desc_text(fields: dict) -> str:
    desc = fields.get("description")
    if not desc:
        return ""
    if isinstance(desc, str):
        return desc
    return _adf_to_text(desc)


def _parse_depends(desc: str) -> list[str]:
    m = DEPENDS_RE.search(desc or "")
    if not m:
        return []
    line = m.group(1)
    if line.strip().lower().startswith("none"):
        return []
    return TAG_RE.findall(line)


def _subtask_tag(summary: str) -> str:
    """Pull the TAG-NN out of a subtask summary like 'FND-01 · Repo & CI'."""
    m = LEADING_TAG_RE.search(summary or "")
    return m.group(1) if m else ""


def _sprint_issues(sprint_id: int) -> list[dict]:
    issues = []
    start = 0
    while True:
        data = _get(f"/rest/agile/1.0/sprint/{sprint_id}/issue", {
            "startAt": start,
            "maxResults": 100,
            "fields": "summary,status,issuetype,parent,description,subtasks",
        })
        batch = data.get("issues", [])
        issues.extend(batch)
        if start + len(batch) >= data.get("total", 0) or not batch:
            break
        start += len(batch)
    return issues


def _from_json(path: pathlib.Path) -> tuple[dict, list[dict]]:
    """Read the sprint and its issues from the JSON format in the module docstring."""
    data = json.loads(path.read_text(encoding="utf-8"))
    issues = []
    for item in data["issues"]:
        fields = {
            "summary": item["summary"],
            "status": {"name": item["status"]},
            "issuetype": {
                "name": item["type"],
                "subtask": item["type"].lower() in ("subtask", "sub-task"),
            },
            "description": f"Depends on: {item['depends']}" if item.get("depends") else "",
        }
        if item.get("parent"):
            fields["parent"] = {"key": item["parent"]}
        issues.append({"key": item["key"], "fields": fields})
    return data["sprint"], issues


def _mermaid_node_id(tag: str) -> str:
    return tag.replace("-", "")


def _status_class(status_name: str) -> str:
    return STATUS_CLASS.get(status_name, "todo")


def _render(sprint: dict, issues: list[dict]) -> str:
    stories = [i for i in issues if i["fields"]["issuetype"]["name"].lower() in ("story", "task")]
    subtasks = [i for i in issues if i["fields"]["issuetype"].get("subtask")]

    story_by_key = {s["key"]: s for s in stories}
    for s in stories:
        s["_subtasks"] = []
    for sub in subtasks:
        parent = sub["fields"].get("parent")
        if parent and parent["key"] in story_by_key:
            story_by_key[parent["key"]]["_subtasks"].append(sub)
        sub["_tag"] = _subtask_tag(sub["fields"]["summary"])
        sub["_depends"] = _parse_depends(_desc_text(sub["fields"]))
        sub["_status"] = sub["fields"]["status"]["name"]

    tag_to_sub = {s["_tag"]: s for s in subtasks if s["_tag"]}
    unblocks: dict[str, list[str]] = {t: [] for t in tag_to_sub}
    for sub in subtasks:
        for dep in sub["_depends"]:
            if dep in unblocks:
                unblocks[dep].append(sub["_tag"])

    status_counts: dict[str, int] = {}
    for sub in subtasks:
        status_counts[sub["_status"]] = status_counts.get(sub["_status"], 0) + 1
    total = len(subtasks)
    done = sum(c for s, c in status_counts.items() if _status_class(s) == "done")
    progress = sum(c for s, c in status_counts.items() if _status_class(s) in ("progress", "review"))
    todo = total - done - progress
    pct = int(round(100 * done / total)) if total else 0

    sprint_name = sprint.get("name", "")
    start_date = (sprint.get("startDate") or "")[:10]
    end_date = (sprint.get("endDate") or "")[:10]
    dates = f"{start_date} → {end_date}" if start_date and end_date else "dates TBD"

    mermaid_lines = [
        "flowchart LR",
        "  classDef todo fill:#f1f5f9,stroke:#94a3b8,color:#475569",
        "  classDef progress fill:#fef3c7,stroke:#f59e0b,color:#92400e",
        "  classDef review fill:#ede9fe,stroke:#8b5cf6,color:#5b21b6",
        "  classDef done fill:#d1fae5,stroke:#10b981,color:#065f46",
        "  classDef blocked fill:#fee2e2,stroke:#ef4444,color:#991b1b",
        "",
    ]

    for story in sorted(stories, key=lambda s: int(s["key"].split("-")[1])):
        if not story["_subtasks"]:
            continue
        story_label = html.escape(story["fields"]["summary"]).replace('"', "&quot;")
        mermaid_lines.append(f'  subgraph {story["key"].replace("-", "")}["{story["key"]} · {story_label}"]')
        for sub in story["_subtasks"]:
            if not sub["_tag"]:
                continue
            label = html.escape(sub["fields"]["summary"]).replace('"', "&quot;").replace("&", "&amp;")
            node_id = _mermaid_node_id(sub["_tag"])
            mermaid_lines.append(f'    {node_id}["{label}"]')
        mermaid_lines.append("  end")

    mermaid_lines.append("")
    for sub in subtasks:
        if not sub["_tag"]:
            continue
        for dep in sub["_depends"]:
            if dep in tag_to_sub:
                mermaid_lines.append(f"  {_mermaid_node_id(dep)} --> {_mermaid_node_id(sub['_tag'])}")

    mermaid_lines.append("")
    by_class: dict[str, list[str]] = {}
    for sub in subtasks:
        if not sub["_tag"]:
            continue
        cls = _status_class(sub["_status"])
        by_class.setdefault(cls, []).append(_mermaid_node_id(sub["_tag"]))
    for cls, nodes in by_class.items():
        mermaid_lines.append(f"  class {','.join(nodes)} {cls}")

    mermaid_lines.append("")
    for sub in subtasks:
        if not sub["_tag"]:
            continue
        url = f"https://{SITE}/browse/{sub['key']}"
        mermaid_lines.append(f'  click {_mermaid_node_id(sub["_tag"])} href "{url}" _blank')

    mermaid = "\n".join(mermaid_lines)

    rows = []
    for sub in sorted(subtasks, key=lambda s: (s["fields"].get("parent", {}).get("key", ""), s["_tag"])):
        if not sub["_tag"]:
            continue
        story_key = sub["fields"].get("parent", {}).get("key", "—")
        status = sub["_status"]
        cls = _status_class(status)
        depends = ", ".join(sub["_depends"]) or "—"
        unb = ", ".join(sorted(unblocks.get(sub["_tag"], []))) or "—"
        rows.append(
            f'<tr>'
            f'<td><a class="key-link" href="https://{SITE}/browse/{sub["key"]}">{sub["key"]}</a></td>'
            f'<td>{html.escape(sub["fields"]["summary"])}</td>'
            f'<td><code>{story_key}</code></td>'
            f'<td><span class="chip {cls}"><span class="dot"></span>{html.escape(status)}</span></td>'
            f'<td>{html.escape(depends)}</td>'
            f'<td>{html.escape(unb)}</td>'
            f"</tr>"
        )

    def chip(sub: dict) -> str:
        summary = sub["fields"]["summary"]
        short = summary if len(summary) <= 34 else summary[:33].rstrip() + "…"
        return (
            f'<a class="chip {_status_class(sub["_status"])}" href="https://{SITE}/browse/{sub["key"]}"'
            f' title="{html.escape(summary)} · {html.escape(sub["_status"])}">'
            f'<span class="dot"></span>{html.escape(short)}</a>'
        )

    wave_of: dict[str, int] = {}

    def wave(tag: str, path: frozenset = frozenset()) -> int:
        """1 for a task with no dependency in the sprint, else one more than its latest dependency."""
        if tag not in wave_of:
            deps = [d for d in tag_to_sub[tag]["_depends"] if d in tag_to_sub and d not in path]
            wave_of[tag] = 1 + max((wave(d, path | {tag}) for d in deps), default=0)
        return wave_of[tag]

    waves: dict[int, list[dict]] = {}
    for tag in sorted(tag_to_sub):
        waves.setdefault(wave(tag), []).append(tag_to_sub[tag])
    wave_cards = []
    for n in sorted(waves):
        title = "▶ Start here" if n == 1 else f"Wave {n}" + (" · finish line" if n == max(waves) else "")
        count = f"{len(waves[n])} task" + ("s" if len(waves[n]) > 1 else "")
        wave_cards.append(
            f'<div class="wave{" start" if n == 1 else ""}"><h3>{title}</h3><div class="count">{count}</div>'
            f'<div class="chips">{"".join(chip(s) for s in waves[n])}</div></div>'
        )

    story_cards = []
    for story in sorted(stories, key=lambda s: int(s["key"].split("-")[1])):
        subs = sorted((s for s in story["_subtasks"] if s["_tag"]), key=lambda s: s["_tag"])
        if not subs:
            continue
        classes = [_status_class(s["_status"]) for s in subs]
        bar = "".join(
            f'<span class="{c}" style="width:{round(100 * classes.count(c) / len(subs), 1)}%"></span>'
            for c in ("done", "review", "progress")
        )
        story_cards.append(
            f'<div class="story-card"><div class="head">'
            f'<a class="key" href="https://{SITE}/browse/{story["key"]}">{story["key"]}</a>'
            f'<span class="count">{classes.count("done")} / {len(subs)} done</span></div>'
            f'<h3>{html.escape(story["fields"]["summary"])}</h3>'
            f'<div class="mini-bar">{bar}</div>'
            f'<div class="chips">{"".join(chip(s) for s in subs)}</div></div>'
        )

    now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    done_pct = round(100 * done / total, 1) if total else 0
    progress_only = sum(c for s, c in status_counts.items() if _status_class(s) == "progress")
    review_only = sum(c for s, c in status_counts.items() if _status_class(s) == "review")
    blocked_only = sum(c for s, c in status_counts.items() if _status_class(s) == "blocked")
    progress_pct_w = round(100 * progress_only / total, 1) if total else 0
    review_pct_w = round(100 * review_only / total, 1) if total else 0
    blocked_pct_w = round(100 * blocked_only / total, 1) if total else 0

    return TEMPLATE.format(
        title=html.escape(sprint_name),
        dates=dates,
        story_count=len(stories),
        subtask_count=total,
        generated=now,
        pct=pct,
        done=done,
        progress=progress,
        todo=todo,
        mermaid=mermaid,
        waves="\n    ".join(wave_cards),
        stories="\n    ".join(story_cards),
        rows="\n      ".join(rows),
        sprint_num=_sprint_num_from_name(sprint_name),
        done_pct=done_pct,
        progress_pct=progress_pct_w,
        review_pct=review_pct_w,
        blocked_pct=blocked_pct_w,
    )


def _sprint_num_from_name(name: str) -> str:
    m = re.match(r"S(\d+)", name)
    return m.group(1) if m else "?"


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>ModHub — {title}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  :root {{
    --bg: #f8fafc; --surface: #ffffff; --text: #0f172a; --muted: #64748b;
    --border: #e2e8f0; --border-strong: #cbd5e1;
    --accent: #4f46e5; --accent-soft: #eef2ff;
    --todo-bg: #f1f5f9; --todo-fg: #475569; --todo-stroke: #94a3b8;
    --progress-bg: #fef3c7; --progress-fg: #92400e; --progress-stroke: #f59e0b;
    --review-bg: #ede9fe; --review-fg: #5b21b6; --review-stroke: #8b5cf6;
    --done-bg: #d1fae5; --done-fg: #065f46; --done-stroke: #10b981;
    --blocked-bg: #fee2e2; --blocked-fg: #991b1b; --blocked-stroke: #ef4444;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans Thai", Arial, sans-serif; font-size: 14px; line-height: 1.5; -webkit-font-smoothing: antialiased; }}
  main {{ max-width: 1180px; margin: 0 auto; padding: 32px 24px 64px; }}
  nav {{ margin-bottom: 20px; }}
  nav a {{ color: var(--muted); text-decoration: none; font-size: 13px; padding: 6px 10px; border-radius: 6px; }}
  nav a:hover {{ color: var(--accent); background: var(--accent-soft); }}

  .hero {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 28px; margin-bottom: 20px; }}
  .hero .eyebrow {{ color: var(--accent); font-size: 12px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 8px; }}
  .hero h1 {{ margin: 0 0 6px; font-size: 24px; font-weight: 700; letter-spacing: -0.01em; }}
  .hero .meta {{ color: var(--muted); font-size: 13px; }}
  .progress-shell {{ margin-top: 22px; background: var(--todo-bg); border-radius: 999px; height: 10px; overflow: hidden; display: flex; }}
  .progress-shell > span {{ display: block; height: 100%; }}
  .progress-shell .done {{ background: var(--done-stroke); }}
  .progress-shell .review {{ background: var(--review-stroke); }}
  .progress-shell .progress {{ background: var(--progress-stroke); }}
  .progress-shell .blocked {{ background: var(--blocked-stroke); }}
  .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-top: 18px; }}
  .stat {{ border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; background: var(--surface); }}
  .stat .label {{ font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; font-weight: 600; }}
  .stat .value {{ font-size: 22px; font-weight: 700; margin-top: 4px; }}
  .stat .value .total {{ color: var(--muted); font-weight: 500; font-size: 14px; }}
  .stat.accent {{ border-color: var(--accent); background: var(--accent-soft); }}
  .stat.accent .label {{ color: var(--accent); }}

  section {{ margin-top: 28px; }}
  section > h2 {{ font-size: 16px; margin: 0 0 4px; font-weight: 600; }}
  section > .section-sub {{ color: var(--muted); font-size: 13px; margin-bottom: 14px; }}

  .chip {{ display: inline-flex; align-items: center; gap: 6px; padding: 3px 9px; border-radius: 999px; font-size: 12px; text-decoration: none; border: 1px solid transparent; white-space: nowrap; }}
  .chip .dot {{ width: 7px; height: 7px; border-radius: 50%; display: inline-block; flex-shrink: 0; }}
  .chip.todo {{ background: var(--todo-bg); color: var(--todo-fg); }}      .chip.todo .dot {{ background: var(--todo-stroke); }}
  .chip.progress {{ background: var(--progress-bg); color: var(--progress-fg); }}  .chip.progress .dot {{ background: var(--progress-stroke); }}
  .chip.review {{ background: var(--review-bg); color: var(--review-fg); }}    .chip.review .dot {{ background: var(--review-stroke); }}
  .chip.done {{ background: var(--done-bg); color: var(--done-fg); }}      .chip.done .dot {{ background: var(--done-stroke); }}
  .chip.blocked {{ background: var(--blocked-bg); color: var(--blocked-fg); }}  .chip.blocked .dot {{ background: var(--blocked-stroke); }}

  .waves {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }}
  .wave {{ background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 14px; }}
  .wave h3 {{ margin: 0 0 4px; font-size: 13px; font-weight: 600; color: var(--text); }}
  .wave .count {{ color: var(--muted); font-size: 11px; font-weight: 500; }}
  .wave .chips {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }}
  .wave .chip {{ white-space: normal; }}
  .wave.start {{ border-color: var(--done-stroke); background: linear-gradient(180deg, var(--done-bg) 0%, var(--surface) 90%); }}
  .wave.start h3 {{ color: var(--done-fg); }}

  .stories {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 12px; }}
  .story-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 16px; display: flex; flex-direction: column; gap: 10px; }}
  .story-card .head {{ display: flex; align-items: baseline; gap: 10px; justify-content: space-between; }}
  .story-card .key {{ font-size: 11px; font-weight: 600; letter-spacing: 0.04em; color: var(--accent); background: var(--accent-soft); padding: 2px 8px; border-radius: 4px; text-decoration: none; }}
  .story-card .key:hover {{ background: var(--accent); color: white; }}
  .story-card .count {{ color: var(--muted); font-size: 12px; }}
  .story-card h3 {{ margin: 0; font-size: 14px; font-weight: 600; }}
  .story-card .mini-bar {{ height: 4px; background: var(--todo-bg); border-radius: 2px; overflow: hidden; display: flex; }}
  .story-card .mini-bar span {{ height: 100%; }}
  .story-card .mini-bar .done {{ background: var(--done-stroke); }}
  .story-card .mini-bar .progress {{ background: var(--progress-stroke); }}
  .story-card .mini-bar .review {{ background: var(--review-stroke); }}
  .story-card .chips {{ display: flex; flex-wrap: wrap; gap: 6px; }}

  .legend {{ display: flex; gap: 14px; flex-wrap: wrap; font-size: 12px; color: var(--muted); margin-bottom: 14px; }}
  .legend-swatch {{ display: inline-flex; align-items: center; gap: 6px; }}
  .legend-swatch .sw {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; }}
  .graph-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 16px; overflow-x: auto; }}

  .table-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th, td {{ text-align: left; padding: 10px 14px; border-bottom: 1px solid var(--border); font-size: 13px; vertical-align: top; }}
  th {{ background: #fafbfd; color: var(--muted); font-weight: 600; font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; }}
  tr:last-child td {{ border-bottom: none; }}
  tr:hover td {{ background: #fafbfd; }}
  td .key-link {{ color: var(--accent); text-decoration: none; font-weight: 600; font-size: 12px; }}
  td .key-link:hover {{ text-decoration: underline; }}
  td code {{ background: var(--todo-bg); padding: 1px 6px; border-radius: 3px; font-size: 11px; color: var(--muted); }}
  code {{ background: var(--todo-bg); padding: 1px 5px; border-radius: 3px; font-size: 12px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
</style>
</head>
<body>
<main>

<nav><a href="./index.html">← All sprints</a></nav>

<header class="hero">
  <div class="eyebrow">Sprint {sprint_num}</div>
  <h1>{title}</h1>
  <div class="meta">{dates} · generated {generated} from Jira · updated by <code>scripts/gen_sprint_status.py</code>, see AGENTS.md</div>

  <div class="progress-shell" aria-label="progress">
    <span class="done"     style="width: {done_pct}%"></span>
    <span class="review"   style="width: {review_pct}%"></span>
    <span class="progress" style="width: {progress_pct}%"></span>
    <span class="blocked"  style="width: {blocked_pct}%"></span>
  </div>

  <div class="stats">
    <div class="stat accent">
      <div class="label">Progress</div>
      <div class="value">{pct}%<span class="total"> of {subtask_count}</span></div>
    </div>
    <div class="stat"><div class="label">Done</div><div class="value">{done}</div></div>
    <div class="stat"><div class="label">In progress</div><div class="value">{progress}</div></div>
    <div class="stat"><div class="label">To do</div><div class="value">{todo}</div></div>
    <div class="stat"><div class="label">Stories</div><div class="value">{story_count}</div></div>
  </div>
</header>

<section>
  <h2>Order of work</h2>
  <div class="section-sub">Waves follow each subtask's "Depends on" line: a task can start once the tasks it depends on are done. Colours show the Jira status.</div>
  <div class="waves">
    {waves}
  </div>
</section>

<section>
  <h2>By story</h2>
  <div class="section-sub">Each story groups its subtasks. Click a key or a task to open it in Jira.</div>
  <div class="stories">
    {stories}
  </div>
</section>

<section>
  <h2>Dependency graph</h2>
  <div class="section-sub">Boxes are stories. Arrows point from a task to the ones it unblocks. Click a node to open in Jira.</div>
  <div class="legend">
    <span class="legend-swatch"><span class="sw" style="background: var(--todo-stroke)"></span>To Do</span>
    <span class="legend-swatch"><span class="sw" style="background: var(--progress-stroke)"></span>In Progress</span>
    <span class="legend-swatch"><span class="sw" style="background: var(--review-stroke)"></span>In Review</span>
    <span class="legend-swatch"><span class="sw" style="background: var(--done-stroke)"></span>Done</span>
    <span class="legend-swatch"><span class="sw" style="background: var(--blocked-stroke)"></span>Blocked</span>
  </div>
  <div class="graph-card">
    <div class="mermaid">
{mermaid}
    </div>
  </div>
</section>

<section>
  <h2>All subtasks</h2>
  <div class="section-sub">Depends-on and unblocks columns come from each subtask's description.</div>
  <div class="table-card">
  <table>
    <thead>
      <tr><th>Key</th><th>Task</th><th>Story</th><th>Status</th><th>Depends on</th><th>Unblocks</th></tr>
    </thead>
    <tbody>
      {rows}
    </tbody>
  </table>
  </div>
</section>

</main>

<script type="module">
  import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
  mermaid.initialize({{
    startOnLoad: true,
    securityLevel: "loose",
    fontFamily: "-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif",
    flowchart: {{ useMaxWidth: true, htmlLabels: true, nodeSpacing: 32, rankSpacing: 60, curve: "basis" }},
    themeVariables: {{
      primaryColor: "#f1f5f9", primaryBorderColor: "#94a3b8", primaryTextColor: "#0f172a",
      lineColor: "#94a3b8", clusterBkg: "#fafbfd", clusterBorder: "#cbd5e1", fontSize: "13px"
    }}
  }});
</script>

</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Regenerate the sprint status page s<N>.html.")
    parser.add_argument("sprint", type=int, help="sprint number, 1 for S1")
    parser.add_argument("--from-json", type=pathlib.Path, help="read the sprint from this JSON file, not the Jira API")
    parser.add_argument("--out", type=pathlib.Path, required=True, help="folder for s<N>.html: a sprint-status worktree")
    args = parser.parse_args()

    if args.from_json:
        sprint, issues = _from_json(args.from_json)
    else:
        board_id = _find_board_id()
        sprint = _find_sprint(board_id, args.sprint)
        issues = _sprint_issues(sprint["id"])
    out = _render(sprint, issues)

    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / f"s{args.sprint}.html"
    path.write_text(out, encoding="utf-8")
    print(f"wrote {path}  ({len(issues)} issues)")


if __name__ == "__main__":
    main()
