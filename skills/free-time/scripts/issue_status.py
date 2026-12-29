#!/usr/bin/env python3
"""Show or set a GitHub issue status for a free-time workspace.

Reads github_repo, github_token_env, and agent_signature from RULES.md.
Refuses to run when issue tracking is off. Never prints the token.

Usage:
  python3 scripts/issue_status.py [--workspace DIR] [--dry-run] ISSUE
  python3 scripts/issue_status.py [--workspace DIR] [--dry-run] ISSUE STATUS
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from free_time_settings import (  # noqa: E402
    load_settings,
    read_token,
    split_repo,
    workspace_root_from_script,
)
from github_client import (  # noqa: E402
    GitHubClient,
    GitHubError,
    match_status,
    status_names,
)

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_OFF = 2
EXIT_UNKNOWN = 3
EXIT_UNAVAILABLE = 4


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Show or set a free-time GitHub issue status."
    )
    parser.add_argument("issue", type=int, help="Issue number")
    parser.add_argument("status", nargs="?", help="Status name to set")
    parser.add_argument(
        "--workspace",
        help="Workspace folder. Defaults to the parent of scripts/.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Look up the issue and status names, but do not change anything.",
    )
    return parser.parse_args(argv)


def current_status_name(issue: dict) -> str:
    status = issue.get("status")
    if isinstance(status, dict) and status.get("name"):
        return str(status["name"])
    return "none"


def print_issue(issue: dict) -> None:
    print(f"issue: {issue.get('number')}")
    print(f"title: {issue.get('title') or ''}")
    print(f"state: {issue.get('state') or ''}")
    print(f"status: {current_status_name(issue)}")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    workspace = (
        Path(args.workspace).resolve()
        if args.workspace
        else workspace_root_from_script(__file__)
    )
    if not workspace.is_dir():
        print(f"Workspace folder not found: {workspace}", file=sys.stderr)
        return EXIT_ERROR

    settings = load_settings(workspace)
    if not settings.issue_tracking_on:
        reason = settings.issue_tracking_reason or "issue_tracking is off"
        print(f"Refusing to run: {reason}.", file=sys.stderr)
        return EXIT_OFF

    if not settings.agent_signature:
        print(
            "agent_signature is missing; set it in RULES.md before using issue tracking.",
            file=sys.stderr,
        )
        return EXIT_ERROR

    repo_parts = split_repo(settings.github_repo)
    if repo_parts is None:
        print(
            "github_repo must be owner/name, or a GitHub remote must be configured.",
            file=sys.stderr,
        )
        return EXIT_ERROR

    token, token_error = read_token(settings)
    if token_error:
        print(token_error, file=sys.stderr)
        return EXIT_ERROR

    owner, repo = repo_parts
    client = GitHubClient(token=token)
    try:
        issue = client.get_issue(owner, repo, args.issue)
    except GitHubError as error:
        print(str(error), file=sys.stderr)
        return EXIT_ERROR

    if "pull_request" in issue:
        print(f"#{args.issue} is a pull request, not an issue.", file=sys.stderr)
        return EXIT_ERROR

    if not args.status:
        print_issue(issue)
        return EXIT_OK

    try:
        statuses = client.list_planning_statuses(owner, repo)
    except GitHubError as error:
        print(str(error), file=sys.stderr)
        return EXIT_ERROR

    if not statuses:
        print(
            "Issue statuses are not available for this repository. "
            "Rely on comments. Close the issue normally when it is settled."
        )
        print("No change made.")
        return EXIT_UNAVAILABLE

    matched = match_status(args.status, statuses)
    if matched is None:
        available = ", ".join(status_names(statuses)) or "(none)"
        print(f"Unknown status: {args.status}")
        print(f"Available statuses: {available}")
        print("No change made.")
        return EXIT_UNKNOWN

    print_issue(issue)
    print(f"requested: {matched['name']}")
    if args.dry_run:
        print("dry-run: no change made")
        return EXIT_OK

    try:
        updated = client.set_issue_status(
            owner, repo, args.issue, matched, issue
        )
    except GitHubError as error:
        print(str(error), file=sys.stderr)
        return EXIT_ERROR

    new_status = updated.get("status") or "none"
    if new_status != matched["name"]:
        print(
            "Issue statuses are not available for this repository. "
            "Rely on comments. Close the issue normally when it is settled."
        )
        print("No change made.")
        return EXIT_UNAVAILABLE

    print(f"state: {updated.get('state') or issue.get('state') or ''}")
    print(f"status: {new_status}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
