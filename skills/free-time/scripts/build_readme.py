#!/usr/bin/env python3
"""Build README.md from a flat free-time workspace.

Pure Python 3 standard library. Deterministic and idempotent: the same
workspace files always produce the same README.md.

Customize TOPIC_LANES to match the notes this workspace actually keeps.
A note that matches no lane goes to Other.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

# Example topic lanes. Edit the names and keywords for this workspace.
# Matching is case-insensitive against the note filename and its text.
TOPIC_LANES = [
    ("Tools and workflows", ["tool", "workflow", "script", "automation", "cli", "editor"]),
    ("Science and nature", ["science", "biology", "physics", "climate", "nature", "species"]),
    ("History and culture", ["history", "culture", "language", "art", "music", "archive"]),
    ("Systems and design", ["system", "design", "architecture", "protocol", "network", "interface"]),
]

RESERVED_MARKDOWN = {
    "readme.md",
    "rules.md",
    "questions.md",
    "log.md",
    "pitches.md",
}

RECENT_SESSION_LIMIT = 8
LOG_HEADING = re.compile(r"^##\s+(.+)$")


def workspace_root() -> Path:
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).resolve()
    script_dir = Path(__file__).resolve().parent
    if script_dir.name == "scripts":
        return script_dir.parent
    return Path.cwd().resolve()


def read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def parse_usage(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            return []
        rows = []
        for raw in reader:
            row = {key.strip(): (value or "").strip() for key, value in raw.items() if key}
            if any(row.values()):
                rows.append(row)
        return rows


def parse_number(value: str) -> float | None:
    if value is None:
        return None
    text = value.strip().rstrip("%")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def session_cost(row: dict[str, str]) -> float | None:
    start = parse_number(row.get("start_pct", ""))
    end = parse_number(row.get("end_pct", ""))
    if start is None or end is None:
        return None
    return end - start


def format_number(value: float) -> str:
    if value == int(value):
        return str(int(value))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def markdown_escape(text: str) -> str:
    return text.replace("|", "\\|")


def first_heading_or_line(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("<!--"):
            continue
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip()
        return stripped
    return ""


def research_notes(root: Path) -> list[Path]:
    notes = []
    for path in sorted(root.glob("*.md")):
        if path.name.lower() in RESERVED_MARKDOWN:
            continue
        notes.append(path)
    return notes


def lane_for(path: Path, text: str) -> str:
    haystack = f"{path.stem} {text}".lower()
    for name, keywords in TOPIC_LANES:
        for keyword in keywords:
            if keyword.lower() in haystack:
                return name
    return "Other"


def parse_log_sessions(text: str) -> list[tuple[str, list[str]]]:
    sessions: list[tuple[str, list[str]]] = []
    current_title: str | None = None
    current_body: list[str] = []
    in_comment = False

    for line in text.splitlines():
        stripped = line.strip()
        if "<!--" in stripped:
            in_comment = True
        if in_comment:
            if "-->" in stripped:
                in_comment = False
            continue
        match = LOG_HEADING.match(line)
        if match:
            if current_title is not None:
                sessions.append((current_title, current_body))
            current_title = match.group(1).strip()
            current_body = []
            continue
        if current_title is not None:
            current_body.append(line.rstrip())

    if current_title is not None:
        sessions.append((current_title, current_body))
    return sessions


def glance_rows(rows: list[dict[str, str]]) -> list[tuple[str, str]]:
    session_count = len(rows)
    clean_count = sum(1 for row in rows if row.get("clean", "").lower() == "yes")
    costs = [cost for cost in (session_cost(row) for row in rows) if cost is not None]
    total_cost = sum(costs) if costs else 0.0
    average_cost = (total_cost / len(costs)) if costs else 0.0

    yield_counts = {"pitch": 0, "falsification": 0, "synthesis": 0, "confirm": 0}
    for row in rows:
        label = row.get("yield", "").strip().lower()
        if label in yield_counts:
            yield_counts[label] += 1

    latest_rules = ""
    for row in reversed(rows):
        value = row.get("rules_version", "").strip()
        if value:
            latest_rules = value
            break

    if session_count == 0:
        return [
            ("Sessions", "0"),
            ("Clean sessions", "0"),
            ("Total usage points", "0"),
            ("Average usage points", "n/a"),
            ("Yield: pitch", "0"),
            ("Yield: falsification", "0"),
            ("Yield: synthesis", "0"),
            ("Yield: confirm", "0"),
            ("Latest rules_version", "n/a"),
        ]

    return [
        ("Sessions", str(session_count)),
        ("Clean sessions", str(clean_count)),
        ("Total usage points", format_number(total_cost) if costs else "n/a"),
        ("Average usage points", format_number(average_cost) if costs else "n/a"),
        ("Yield: pitch", str(yield_counts["pitch"])),
        ("Yield: falsification", str(yield_counts["falsification"])),
        ("Yield: synthesis", str(yield_counts["synthesis"])),
        ("Yield: confirm", str(yield_counts["confirm"])),
        ("Latest rules_version", latest_rules or "n/a"),
    ]


def render_quick_links(root: Path) -> list[str]:
    links = [
        ("RULES.md", "RULES.md"),
        ("questions.md", "questions.md"),
        ("log.md", "log.md"),
        ("usage.csv", "usage.csv"),
        ("scripts/", "scripts/"),
    ]
    lines = ["## Quick links", ""]
    for label, target in links:
        path = root / target.rstrip("/")
        if target.endswith("/"):
            exists = path.is_dir()
        else:
            exists = path.is_file()
        if exists:
            lines.append(f"- [{label}]({target})")
        else:
            lines.append(f"- {label} (missing)")
    lines.append("")
    return lines


def render_glance(rows: list[dict[str, str]]) -> list[str]:
    lines = [
        "## At a glance",
        "",
        "| Metric | Value |",
        "| --- | --- |",
    ]
    for metric, value in glance_rows(rows):
        lines.append(f"| {markdown_escape(metric)} | {markdown_escape(value)} |")
    lines.append("")
    return lines


def render_pitches(root: Path) -> list[str]:
    pitches_path = root / "pitches.md"
    if not pitches_path.is_file():
        return []
    text = read_text(pitches_path).strip()
    lines = ["## Top pitches", ""]
    if not text:
        lines.append("No pitches recorded yet.")
        lines.append("")
        return lines
    body_lines = []
    for line in text.splitlines():
        if line.startswith("# "):
            continue
        body_lines.append(line)
    body = "\n".join(body_lines).strip()
    if body:
        lines.append(body)
    else:
        lines.append("No pitches recorded yet.")
    lines.append("")
    return lines


def render_recent_sessions(log_text: str) -> list[str]:
    sessions = parse_log_sessions(log_text)
    if not sessions:
        return []
    recent = sessions[-RECENT_SESSION_LIMIT:]
    lines = ["## Recent sessions", ""]
    for title, body in reversed(recent):
        lines.append(f"### {title}")
        lines.append("")
        body_text = "\n".join(body).strip()
        if body_text:
            lines.append(body_text)
            lines.append("")
        else:
            lines.append("No details recorded.")
            lines.append("")
    return lines


def render_topics(root: Path) -> list[str]:
    notes = research_notes(root)
    if not notes:
        return []

    grouped: dict[str, list[tuple[str, str]]] = {name: [] for name, _ in TOPIC_LANES}
    grouped["Other"] = []

    for path in notes:
        text = read_text(path)
        lane = lane_for(path, text)
        summary = first_heading_or_line(text) or path.stem
        grouped.setdefault(lane, []).append((path.name, summary))

    lines = ["## Topics", ""]
    lane_order = [name for name, _ in TOPIC_LANES] + ["Other"]
    for lane in lane_order:
        items = grouped.get(lane, [])
        if not items:
            continue
        lines.append("<details>")
        lines.append(f"<summary>{lane} ({len(items)})</summary>")
        lines.append("")
        for filename, summary in items:
            lines.append(f"- [{filename}]({filename}) — {summary}")
        lines.append("")
        lines.append("</details>")
        lines.append("")
    return lines


def build_readme(root: Path) -> str:
    usage_rows = parse_usage(root / "usage.csv")
    log_text = read_text(root / "log.md")

    lines = [
        "# Free time",
        "",
        "Auto-generated index of this free-time workspace. Do not edit by hand.",
        "Rebuild with `python3 scripts/build_readme.py`.",
        "",
    ]
    lines.extend(render_quick_links(root))
    lines.extend(render_glance(usage_rows))
    lines.extend(render_pitches(root))
    lines.extend(render_recent_sessions(log_text))
    lines.extend(render_topics(root))

    text = "\n".join(lines).rstrip() + "\n"
    return text


def main() -> int:
    root = workspace_root()
    if not root.is_dir():
        print(f"Workspace folder not found: {root}", file=sys.stderr)
        return 1
    readme = build_readme(root)
    (root / "README.md").write_text(readme, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
