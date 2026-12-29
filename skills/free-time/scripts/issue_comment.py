#!/usr/bin/env python3
"""Post a signed GitHub issue comment for a free-time workspace.

Reads the comment body from stdin. Reads github_repo, github_token_env, and
agent_signature from RULES.md. Refuses to run when issue tracking is off.
Never prints the token.

Usage:
  python3 scripts/issue_comment.py [--workspace DIR] [--dry-run] ISSUE < comment.md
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
from github_client import GitHubClient, GitHubError  # noqa: E402

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_OFF = 2


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Post a signed free-time GitHub issue comment from stdin."
    )
    parser.add_argument("issue", type=int, help="Issue number")
    parser.add_argument(
        "--workspace",
        help="Workspace folder. Defaults to the parent of scripts/.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the signed comment, but do not post it.",
    )
    return parser.parse_args(argv)


def signed_body(body: str, signature: str) -> str:
    text = body.replace("\r\n", "\n").rstrip()
    sign_line = f"— {signature}"
    if text.endswith(sign_line) or text.endswith(signature):
        return text + "\n"
    if text:
        return f"{text}\n\n{sign_line}\n"
    return f"{sign_line}\n"


def main(argv: list[str] | None = None, stdin=None) -> int:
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
            "agent_signature is missing; set it in RULES.md before posting.",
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

    source = sys.stdin if stdin is None else stdin
    body = source.read()
    if not body.strip():
        print("Comment body from stdin is empty.", file=sys.stderr)
        return EXIT_ERROR

    comment = signed_body(body, settings.agent_signature)
    print(f"issue: {args.issue}")
    print("comment:")
    print(comment, end="" if comment.endswith("\n") else "\n")

    if args.dry_run:
        print("dry-run: comment not posted")
        return EXIT_OK

    token, token_error = read_token(settings)
    if token_error:
        print(token_error, file=sys.stderr)
        return EXIT_ERROR

    owner, repo = repo_parts
    client = GitHubClient(token=token)
    try:
        issue = client.get_issue(owner, repo, args.issue)
        if "pull_request" in issue:
            print(f"#{args.issue} is a pull request, not an issue.", file=sys.stderr)
            return EXIT_ERROR
        created = client.create_comment(owner, repo, args.issue, comment)
    except GitHubError as error:
        print(str(error), file=sys.stderr)
        return EXIT_ERROR

    html_url = created.get("html_url") or ""
    print(f"posted: {html_url}".rstrip())
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
