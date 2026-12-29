#!/usr/bin/env python3
"""Parse free-time RULES.md settings for version control and issue tracking.

A missing setting counts as off. This module never reads, prints, or returns
the value of a GitHub token. It only reads the name of the environment
variable that holds the token.
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

SETTING_KEYS = (
    "version_control",
    "issue_tracking",
    "github_repo",
    "github_branch",
    "github_token_env",
    "agent_signature",
)

ON_VALUES = {"on", "yes", "true"}
OFF_VALUES = {"off", "no", "false", ""}

KEY_LINE = re.compile(
    r"^(version_control|issue_tracking|github_repo|github_branch|"
    r"github_token_env|agent_signature)\s*:\s*(.*?)\s*$",
    re.IGNORECASE,
)

GITHUB_REMOTE = re.compile(
    r"(?:https://(?:[^/@\s]+@)?github\.com/|git@github\.com:|ssh://(?:git@)?github\.com/)"
    r"([^/\s]+)/([^/\s]+?)(?:\.git)?/?$",
    re.IGNORECASE,
)

TOKEN_VALUE = re.compile(r"^(ghp_|github_pat_|gho_|ghu_|ghs_|ghr_)", re.IGNORECASE)
ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
REPO_NAME = re.compile(r"^[^/\s]+/[^/\s]+$")


@dataclass(frozen=True)
class Settings:
    version_control: str
    issue_tracking: str
    github_repo: str
    github_branch: str
    github_token_env: str
    agent_signature: str
    raw_issue_tracking: str
    issue_tracking_reason: str

    @property
    def version_control_on(self) -> bool:
        return self.version_control == "on"

    @property
    def issue_tracking_on(self) -> bool:
        return self.issue_tracking == "on"


def workspace_root_from_script(script_file: str) -> Path:
    script_dir = Path(script_file).resolve().parent
    if script_dir.name == "scripts":
        return script_dir.parent
    return Path.cwd().resolve()


def read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def normalize_switch(value: str) -> str:
    text = (value or "").strip().strip("`").strip().lower()
    if text in ON_VALUES:
        return "on"
    return "off"


def parse_rules_text(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    in_comment = False
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if "<!--" in line:
            in_comment = True
        if in_comment:
            if "-->" in line:
                in_comment = False
            continue
        if not line or line.startswith("#"):
            continue
        match = KEY_LINE.match(line)
        if not match:
            continue
        key = match.group(1).lower()
        value = match.group(2).strip().strip("`").strip()
        found[key] = value
    return found


def parse_rules_file(path: Path) -> dict[str, str]:
    return parse_rules_text(read_text(path))


def github_remotes(workspace: Path) -> list[tuple[str, str, str]]:
    """Return (remote_name, owner, repo) for each GitHub remote."""
    if not (workspace / ".git").exists() and not _git_dir_exists(workspace):
        return []
    try:
        result = subprocess.run(
            ["git", "-C", str(workspace), "remote", "-v"],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return []
    if result.returncode != 0:
        return []
    remotes: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        name, url = parts[0], parts[1]
        match = GITHUB_REMOTE.search(url)
        if not match:
            continue
        owner, repo = match.group(1), match.group(2)
        item = (name, owner, repo)
        if item not in seen:
            seen.add(item)
            remotes.append(item)
    return remotes


def _git_dir_exists(workspace: Path) -> bool:
    try:
        result = subprocess.run(
            ["git", "-C", str(workspace), "rev-parse", "--is-inside-work-tree"],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return False
    return result.returncode == 0 and result.stdout.strip() == "true"


def git_toplevel(workspace: Path) -> Path | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(workspace), "rev-parse", "--show-toplevel"],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    return Path(result.stdout.strip()).resolve()


def current_branch(workspace: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(workspace), "rev-parse", "--abbrev-ref", "HEAD"],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return ""
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def has_any_remote(workspace: Path) -> bool:
    try:
        result = subprocess.run(
            ["git", "-C", str(workspace), "remote"],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return False
    if result.returncode != 0:
        return False
    return any(line.strip() for line in result.stdout.splitlines())


def resolve_repo(parsed: dict[str, str], workspace: Path) -> str:
    configured = (parsed.get("github_repo") or "").strip()
    if configured:
        return configured
    remotes = github_remotes(workspace)
    if not remotes:
        return ""
    _name, owner, repo = remotes[0]
    return f"{owner}/{repo}"


def load_settings(workspace: Path) -> Settings:
    parsed = parse_rules_file(workspace / "RULES.md")
    version_control = normalize_switch(parsed.get("version_control", ""))
    raw_issue_tracking = normalize_switch(parsed.get("issue_tracking", ""))
    github_repo = resolve_repo(parsed, workspace)
    github_branch = (parsed.get("github_branch") or "").strip()
    github_token_env = (parsed.get("github_token_env") or "").strip()
    agent_signature = (parsed.get("agent_signature") or "").strip()

    issue_tracking = raw_issue_tracking
    reason = ""
    if raw_issue_tracking == "on":
        if version_control != "on":
            issue_tracking = "off"
            reason = (
                "issue_tracking is on but version_control is off; "
                "treating issue_tracking as off"
            )
        elif not github_remotes(workspace):
            issue_tracking = "off"
            reason = (
                "issue_tracking is on but no GitHub remote is configured; "
                "treating issue_tracking as off"
            )
        elif github_repo and not REPO_NAME.match(github_repo):
            issue_tracking = "off"
            reason = (
                "issue_tracking is on but github_repo is not owner/name; "
                "treating issue_tracking as off"
            )

    return Settings(
        version_control=version_control,
        issue_tracking=issue_tracking,
        github_repo=github_repo,
        github_branch=github_branch,
        github_token_env=github_token_env,
        agent_signature=agent_signature,
        raw_issue_tracking=raw_issue_tracking,
        issue_tracking_reason=reason,
    )


def token_env_problem(settings: Settings) -> str | None:
    name = settings.github_token_env
    if not name:
        return "github_token_env is missing; set it to the NAME of the environment variable that holds the token"
    if TOKEN_VALUE.match(name) or " " in name or not ENV_NAME.match(name):
        return (
            "github_token_env must be the NAME of an environment variable, "
            "not the token itself"
        )
    return None


def read_token(settings: Settings) -> tuple[str | None, str | None]:
    """Return (token, error). Never include the token in the error string."""
    problem = token_env_problem(settings)
    if problem:
        return None, problem
    value = os.environ.get(settings.github_token_env, "")
    if not value:
        return None, (
            f"environment variable {settings.github_token_env} is not set"
        )
    return value, None


def split_repo(repo: str) -> tuple[str, str] | None:
    if not REPO_NAME.match(repo or ""):
        return None
    owner, name = repo.split("/", 1)
    return owner, name
