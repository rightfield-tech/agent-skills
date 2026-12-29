#!/usr/bin/env python3
"""Build README.md from a flat free-time workspace.

Pure Python 3 standard library. When issue tracking is off or missing, the
same workspace files always produce the same README.md and the script makes
no network calls. When issue tracking is on, the index also lists open
GitHub issues.

Running this script can also do two safe, one-time upgrades:

- Rewrite a 12-column v1 usage.csv into the 18-column v2 layout.
- Copy a non-generated README.md to README.v1.bak.md before replacing it.
  If that backup cannot be saved, README.md is left unchanged.

Customize TOPIC_LANES to match the notes this workspace actually keeps.
A note that matches no lane goes to Other.

Topic keywords match whole words. Hyphens and underscores are word
separators, so "cli" matches "cli-tool" and does not match "climate".
"""

from __future__ import annotations

import csv
import io
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

# Example topic lanes. Edit the names and keywords for this workspace.
# Matching is case-insensitive against whole words in the note filename
# and its text. Hyphens and underscores separate words.
TOPIC_LANES = [
    ("Tools and workflows", ["tool", "workflow", "script", "automation", "cli", "editor"]),
    ("Science and nature", ["science", "biology", "physics", "climate", "nature", "species"]),
    ("History and culture", ["history", "culture", "language", "art", "music", "archive"]),
    ("Systems and design", ["system", "design", "architecture", "protocol", "network", "interface"]),
]

RESERVED_MARKDOWN = {
    "readme.md",
    "readme.v1.bak.md",
    "rules.md",
    "questions.md",
    "log.md",
    "pitches.md",
    "issue_template.md",
}

RECENT_SESSION_LIMIT = 8
LOG_HEADING = re.compile(r"^##\s+(.+)$")
WORD_SEPARATORS = re.compile(r"[-_]+")

README_BACKUP_NAME = "README.v1.bak.md"
GENERATED_README_MARK = "Auto-generated index of this free-time workspace. Do not edit by hand."

V1_HEADER = [
    "date",
    "trigger",
    "start_time",
    "end_time",
    "predicted_pct",
    "start_pct",
    "end_pct",
    "threads_touched",
    "files_changed",
    "web_lookups",
    "questions_added",
    "questions_closed",
]

V2_HEADER = [
    "date",
    "trigger",
    "start_time",
    "end_time",
    "predicted_pct",
    "start_pct",
    "end_pct",
    "threads_touched",
    "files_changed",
    "web_lookups",
    "searches",
    "fetches",
    "questions_added",
    "questions_closed",
    "clean",
    "rules_version",
    "yield",
    "yield_note",
]

# Blank yield and yield_note, plus these counters at 0 or blank, mark a skip.
SKIP_COUNTERS = (
    "threads_touched",
    "files_changed",
    "web_lookups",
    "searches",
    "fetches",
    "questions_added",
    "questions_closed",
)

YIELD_LABELS = ("pitch", "falsification", "synthesis", "confirm", "none")

V1_BLANKS = ("searches", "fetches", "clean", "yield", "yield_note")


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


def canonical_field(name: str) -> str:
    cleaned = name.strip().lstrip("\ufeff")
    if cleaned == "trigger (on_demand|scheduled)":
        return "trigger"
    return cleaned


def canonical_header(cells: list[str]) -> list[str]:
    return [canonical_field(cell) for cell in cells]


def parse_usage(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            return []
        reader.fieldnames = [canonical_field(name) if name else name for name in reader.fieldnames]
        rows = []
        for raw in reader:
            row = {
                key.strip(): (value or "").strip()
                for key, value in raw.items()
                if key
            }
            if any(row.values()):
                rows.append(row)
        return rows


def migrate_v1_usage(path: Path) -> str | None:
    """Rewrite a clean v1 usage.csv to the v2 header.

    Returns an error string when the file looks like v1 but a row width
    does not match, and the file is left unchanged. Returns None when
    the file was rewritten or did not need a rewrite.
    """
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return None
    rows = list(csv.reader(io.StringIO(text, newline="")))
    if not rows:
        return None
    header = canonical_header(rows[0])
    if header != V1_HEADER:
        return None

    data_rows = []
    for row in rows[1:]:
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != len(V1_HEADER):
            return (
                "usage.csv has a v1 header but a row with a different width; "
                "left usage.csv unchanged"
            )
        data_rows.append(row)

    v1_index = {name: index for index, name in enumerate(V1_HEADER)}
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(V2_HEADER)
    for row in data_rows:
        mapped = []
        for column in V2_HEADER:
            if column == "rules_version":
                mapped.append("v1")
            elif column in V1_BLANKS:
                mapped.append("")
            else:
                mapped.append(row[v1_index[column]])
        writer.writerow(mapped)
    path.write_text(buffer.getvalue(), encoding="utf-8")
    return None


def preserve_legacy_readme(root: Path) -> bool:
    """Back up a hand-written README before the generated index replaces it.

    A generated index is detected by GENERATED_README_MARK and is not
    backed up. Returns False when README.md must not be overwritten.
    """
    readme = root / "README.md"
    if not readme.is_file():
        return True
    text = read_text(readme)
    if GENERATED_README_MARK in text:
        return True
    backup = root / README_BACKUP_NAME
    if not backup.exists():
        backup.write_text(text, encoding="utf-8")
    if not backup.is_file():
        print(
            f"Refusing to overwrite README.md because {README_BACKUP_NAME} could not be saved.",
            file=sys.stderr,
        )
        return False
    return True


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


def is_zero_counter(value: str) -> bool:
    text = (value or "").strip()
    if not text:
        return True
    number = parse_number(text)
    return number == 0


def is_skipped(row: dict[str, str]) -> bool:
    """A skip has blank yield and yield_note and zero work counters.

    Missing counters count as blank. A yield of none is real work that
    found nothing to keep, so it is not a skip.
    """
    if row.get("yield", "").strip() or row.get("yield_note", "").strip():
        return False
    return all(is_zero_counter(row.get(column, "")) for column in SKIP_COUNTERS)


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
        name = path.name.lower()
        if name in RESERVED_MARKDOWN or name.endswith(".bak.md"):
            continue
        notes.append(path)
    return notes


def normalize_words(text: str) -> str:
    return WORD_SEPARATORS.sub(" ", text.lower())


def keyword_matches(keyword: str, haystack: str) -> bool:
    needle = normalize_words(keyword).strip()
    if not needle:
        return False
    pattern = r"\b" + re.escape(needle) + r"\b"
    return re.search(pattern, normalize_words(haystack)) is not None


def lane_for(path: Path, text: str) -> str:
    haystack = f"{path.stem} {text}"
    for name, keywords in TOPIC_LANES:
        for keyword in keywords:
            if keyword_matches(keyword, haystack):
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
    skipped_count = sum(1 for row in rows if is_skipped(row))
    worked = [row for row in rows if not is_skipped(row)]
    session_count = len(worked)
    clean_count = sum(1 for row in worked if row.get("clean", "").lower() == "yes")
    all_costs = [cost for cost in (session_cost(row) for row in rows) if cost is not None]
    worked_costs = [cost for cost in (session_cost(row) for row in worked) if cost is not None]
    total_cost = sum(all_costs) if all_costs else 0.0
    average_cost = (sum(worked_costs) / len(worked_costs)) if worked_costs else 0.0

    yield_counts = {label: 0 for label in YIELD_LABELS}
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

    if not rows:
        metrics = [
            ("Sessions", "0"),
            ("Clean sessions", "0"),
            ("Total usage points", "0"),
            ("Average usage points", "n/a"),
        ]
    else:
        metrics = [("Sessions", str(session_count))]
        if skipped_count:
            metrics.append(("Skipped", str(skipped_count)))
        metrics.extend(
            [
                ("Clean sessions", str(clean_count)),
                ("Total usage points", format_number(total_cost) if all_costs else "n/a"),
                ("Average usage points", format_number(average_cost) if worked_costs else "n/a"),
            ]
        )

    for label in YIELD_LABELS:
        metrics.append((f"Yield: {label}", str(yield_counts[label])))
    metrics.append(("Latest rules_version", latest_rules or "n/a"))
    return metrics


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


def issues_page_url(repo: str) -> str:
    return f"https://github.com/{repo}/issues"


def render_open_questions(root: Path) -> list[str]:
    """List open GitHub issues when issue tracking is on.

    Makes no network call when issue tracking is off or missing. If GitHub
    cannot be read, links to the issues page instead of failing.
    """
    try:
        from free_time_settings import load_settings, read_token, split_repo
        from github_client import GitHubClient, GitHubError, is_pull_request
    except ImportError:
        return []

    settings = load_settings(root)
    if not settings.issue_tracking_on:
        return []

    lines = ["## Open questions", ""]
    repo = settings.github_repo
    parts = split_repo(repo) if repo else None
    fallback = issues_page_url(repo) if parts else ""

    token, token_error = read_token(settings)
    if token_error or parts is None:
        if fallback:
            lines.append(
                f"GitHub issues could not be read. See the [issues page]({fallback})."
            )
        else:
            lines.append("GitHub issues could not be read.")
        lines.append("")
        return lines

    owner, name = parts
    try:
        items = GitHubClient(token=token).list_open_issues(owner, name)
    except GitHubError:
        lines.append(
            f"GitHub issues could not be read. See the [issues page]({fallback})."
        )
        lines.append("")
        return lines

    issues = [item for item in items if not is_pull_request(item)]
    if not issues:
        lines.append("No open issues.")
        lines.append("")
        return lines

    for item in issues:
        number = item.get("number")
        title = markdown_escape(str(item.get("title") or f"Issue {number}"))
        url = item.get("html_url") or f"{fallback}/{number}"
        status = item.get("status")
        status_name = ""
        if isinstance(status, dict) and status.get("name"):
            status_name = str(status["name"])
        labels = []
        for label in item.get("labels") or []:
            if isinstance(label, dict) and label.get("name"):
                labels.append(str(label["name"]))
            elif isinstance(label, str):
                labels.append(label)
        extra = []
        if status_name:
            extra.append(status_name)
        if labels:
            extra.append(", ".join(labels))
        suffix = f" — {'; '.join(extra)}" if extra else ""
        lines.append(f"- [#{number} {title}]({url}){suffix}")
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
        GENERATED_README_MARK,
        "Rebuild with `python3 scripts/build_readme.py`.",
        "",
    ]
    lines.extend(render_quick_links(root))
    lines.extend(render_glance(usage_rows))
    lines.extend(render_open_questions(root))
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
    migration_error = migrate_v1_usage(root / "usage.csv")
    if migration_error:
        print(migration_error, file=sys.stderr)
    if not preserve_legacy_readme(root):
        return 1
    readme = build_readme(root)
    (root / "README.md").write_text(readme, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
