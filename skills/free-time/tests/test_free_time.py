#!/usr/bin/env python3
"""Tests for free-time settings, issue scripts, and README generation.

These tests never call the live GitHub API to create or change issues.
Network paths use a local mock server or patched clients.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import urlparse

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"
ASSETS = SKILL_ROOT / "assets"
sys.path.insert(0, str(SCRIPTS))

import build_readme  # noqa: E402
import free_time_settings  # noqa: E402
import issue_comment  # noqa: E402
import issue_status  # noqa: E402


TOKEN_ENV = "FREE_TIME_TEST_TOKEN"
TOKEN_VALUE = "test-token-value-do-not-print"
SIGNATURE = "free-time agent"


def write_rules(workspace: Path, **overrides: str) -> None:
    values = {
        "version_control": "off",
        "issue_tracking": "off",
        "github_repo": "example/notes",
        "github_branch": "main",
        "github_token_env": TOKEN_ENV,
        "agent_signature": SIGNATURE,
    }
    values.update(overrides)
    lines = [
        "# Free-time rules",
        "",
        "rules_version: v2",
        "limits_confirmed: yes",
        "",
    ]
    for key, value in values.items():
        if value is None:
            continue
        lines.append(f"{key}: {value}")
    (workspace / "RULES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def init_git_remote(workspace: Path, url: str = "https://github.com/example/notes.git") -> None:
    subprocess.run(["git", "init"], cwd=workspace, check=True, capture_output=True)
    subprocess.run(
        ["git", "remote", "add", "origin", url],
        cwd=workspace,
        check=True,
        capture_output=True,
    )


def copy_runtime_scripts(workspace: Path) -> None:
    dest = workspace / "scripts"
    dest.mkdir(exist_ok=True)
    for name in (
        "build_readme.py",
        "free_time_settings.py",
        "github_client.py",
        "issue_status.py",
        "issue_comment.py",
    ):
        shutil.copy(SCRIPTS / name, dest / name)


class MockGitHub:
    def __init__(self) -> None:
        self.issues = {
            7: {
                "number": 7,
                "title": "Which climate note should stay open?",
                "state": "open",
                "html_url": "https://github.com/example/notes/issues/7",
                "status": {"id": 3, "name": "Todo", "category": "planned"},
                "labels": [{"name": "question"}],
                "node_id": "ISSUE_7",
            }
        }
        self.listed = [
            self.issues[7],
            {
                "number": 8,
                "title": "A pull request",
                "state": "open",
                "html_url": "https://github.com/example/notes/pull/8",
                "pull_request": {"url": "https://api.github.com/repos/example/notes/pulls/8"},
                "labels": [],
            },
        ]
        self.statuses = [
            {"id": 1, "name": "Draft", "category": "backlog"},
            {"id": 2, "name": "Backlog", "category": "backlog"},
            {"id": 3, "name": "Todo", "category": "planned"},
            {"id": 4, "name": "In progress", "category": "started"},
            {"id": 8, "name": "In review", "category": "started"},
            {"id": 5, "name": "Done", "category": "completed"},
        ]
        self.statuses_available = True
        self.comments: list[dict] = []
        self.patches: list[dict] = []
        self.requests: list[tuple[str, str]] = []

    def handler(self):
        mock = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):  # noqa: A003
                return

            def _read_json(self):
                length = int(self.headers.get("Content-Length") or 0)
                if not length:
                    return None
                return json.loads(self.rfile.read(length).decode("utf-8"))

            def _send(self, code, payload):
                body = json.dumps(payload).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):  # noqa: N802
                parsed = urlparse(self.path)
                mock.requests.append(("GET", parsed.path))
                if parsed.path == "/repos/example/notes/issues":
                    self._send(200, mock.listed)
                    return
                if parsed.path == "/repos/example/notes/issues/7":
                    self._send(200, mock.issues[7])
                    return
                if parsed.path == "/repos/example/notes/planning-statuses":
                    if not mock.statuses_available:
                        self._send(404, {"message": "Not Found"})
                        return
                    self._send(200, mock.statuses)
                    return
                self._send(404, {"message": "Not Found"})

            def do_PATCH(self):  # noqa: N802
                parsed = urlparse(self.path)
                mock.requests.append(("PATCH", parsed.path))
                payload = self._read_json() or {}
                mock.patches.append(payload)
                if parsed.path == "/repos/example/notes/issues/7":
                    issue = dict(mock.issues[7])
                    if "status" in payload and mock.statuses_available:
                        issue["status"] = {
                            "id": 0,
                            "name": payload["status"],
                            "category": "started",
                        }
                        if payload["status"] == "Done":
                            issue["state"] = "closed"
                    mock.issues[7] = issue
                    self._send(200, issue)
                    return
                self._send(404, {"message": "Not Found"})

            def do_POST(self):  # noqa: N802
                parsed = urlparse(self.path)
                mock.requests.append(("POST", parsed.path))
                payload = self._read_json() or {}
                if parsed.path == "/repos/example/notes/issues/7/comments":
                    comment = {
                        "id": 1,
                        "body": payload.get("body"),
                        "html_url": "https://github.com/example/notes/issues/7#issuecomment-1",
                    }
                    mock.comments.append(comment)
                    self._send(201, comment)
                    return
                if parsed.path == "/graphql":
                    self._send(200, {"data": {"repository": {"planningStatuses": {"nodes": []}}}})
                    return
                self._send(404, {"message": "Not Found"})

        return Handler


class ServerFixture:
    def __init__(self, mock_github: MockGitHub):
        self.mock_github = mock_github
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), mock_github.handler())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        host, port = self.server.server_address
        self.base = f"http://{host}:{port}"
        return self

    def __exit__(self, exc_type, exc, tb):
        self.server.shutdown()
        self.server.server_close()


class SettingsTests(unittest.TestCase):
    def test_missing_settings_count_as_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            (workspace / "RULES.md").write_text(
                "# Free-time rules\n\nrules_version: v2\nlimits_confirmed: yes\n",
                encoding="utf-8",
            )
            settings = free_time_settings.load_settings(workspace)
            self.assertEqual(settings.version_control, "off")
            self.assertEqual(settings.issue_tracking, "off")
            self.assertFalse(settings.issue_tracking_on)

    def test_explicit_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            write_rules(workspace)
            settings = free_time_settings.load_settings(workspace)
            self.assertEqual(settings.version_control, "off")
            self.assertEqual(settings.issue_tracking, "off")

    def test_issue_tracking_requires_version_control(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            write_rules(workspace, version_control="off", issue_tracking="on")
            init_git_remote(workspace)
            settings = free_time_settings.load_settings(workspace)
            self.assertEqual(settings.raw_issue_tracking, "on")
            self.assertEqual(settings.issue_tracking, "off")
            self.assertIn("version_control is off", settings.issue_tracking_reason)

    def test_issue_tracking_requires_github_remote(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            write_rules(workspace, version_control="on", issue_tracking="on")
            settings = free_time_settings.load_settings(workspace)
            self.assertEqual(settings.issue_tracking, "off")
            self.assertIn("no GitHub remote", settings.issue_tracking_reason)

    def test_issue_tracking_on_with_remote(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            write_rules(workspace, version_control="on", issue_tracking="on")
            init_git_remote(workspace)
            settings = free_time_settings.load_settings(workspace)
            self.assertTrue(settings.issue_tracking_on)
            self.assertEqual(settings.github_repo, "example/notes")
            self.assertEqual(settings.github_token_env, TOKEN_ENV)
            self.assertEqual(settings.agent_signature, SIGNATURE)

    def test_https_remote_with_userinfo_still_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            write_rules(workspace, version_control="on", issue_tracking="on")
            init_git_remote(
                workspace,
                "https://x-access-token:dummy-token@github.com/example/notes.git",
            )
            remotes = free_time_settings.github_remotes(workspace)
            self.assertEqual(remotes, [("origin", "example", "notes")])
            settings = free_time_settings.load_settings(workspace)
            self.assertTrue(settings.issue_tracking_on)

    def test_token_value_is_rejected_as_env_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            write_rules(
                workspace,
                version_control="on",
                issue_tracking="on",
                github_token_env="github_pat_this_is_not_a_real_token",
            )
            init_git_remote(workspace)
            settings = free_time_settings.load_settings(workspace)
            problem = free_time_settings.token_env_problem(settings)
            self.assertIsNotNone(problem)
            self.assertNotIn("github_pat_this_is_not_a_real_token", problem)


class ScriptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.workspace = Path(self.tmp.name)
        copy_runtime_scripts(self.workspace)
        self.env = os.environ.copy()
        self.env[TOKEN_ENV] = TOKEN_VALUE

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, script: str, args: list[str], stdin: str | None = None):
        return subprocess.run(
            [sys.executable, str(self.workspace / "scripts" / script), "--workspace", str(self.workspace), *args],
            input=stdin,
            text=True,
            capture_output=True,
            env=self.env,
        )

    def test_scripts_refuse_when_off(self):
        write_rules(self.workspace)
        status = self.run_script("issue_status.py", ["7"])
        comment = self.run_script("issue_comment.py", ["7"], stdin="Hello\n")
        self.assertEqual(status.returncode, 2)
        self.assertEqual(comment.returncode, 2)
        self.assertIn("issue_tracking is off", status.stderr)
        self.assertIn("issue_tracking is off", comment.stderr)
        self.assertNotIn(TOKEN_VALUE, status.stdout + status.stderr)
        self.assertNotIn(TOKEN_VALUE, comment.stdout + comment.stderr)

    def test_scripts_refuse_when_settings_missing(self):
        (self.workspace / "RULES.md").write_text("rules_version: v2\n", encoding="utf-8")
        status = self.run_script("issue_status.py", ["7"])
        self.assertEqual(status.returncode, 2)

    def test_status_dry_run_unknown_and_set_paths(self):
        write_rules(self.workspace, version_control="on", issue_tracking="on")
        init_git_remote(self.workspace)
        mock_github = MockGitHub()
        with ServerFixture(mock_github) as server:
            self.env["FREE_TIME_GITHUB_API_BASE"] = server.base
            shown = self.run_script("issue_status.py", ["7"])
            self.assertEqual(shown.returncode, 0, shown.stderr)
            self.assertIn("status: Todo", shown.stdout)

            dry = self.run_script("issue_status.py", ["--dry-run", "7", "In progress"])
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertIn("dry-run: no change made", dry.stdout)
            self.assertEqual(mock_github.patches, [])

            unknown = self.run_script("issue_status.py", ["7", "Waiting"])
            self.assertEqual(unknown.returncode, 3)
            self.assertIn("Unknown status: Waiting", unknown.stdout)
            self.assertIn("Available statuses:", unknown.stdout)
            self.assertIn("Draft", unknown.stdout)
            self.assertIn("No change made.", unknown.stdout)
            self.assertEqual(mock_github.patches, [])

            changed = self.run_script("issue_status.py", ["7", "In progress"])
            self.assertEqual(changed.returncode, 0, changed.stderr)
            self.assertEqual(mock_github.patches[-1]["status"], "In progress")
            self.assertNotIn(TOKEN_VALUE, changed.stdout + changed.stderr)

    def test_status_unavailable_path(self):
        write_rules(self.workspace, version_control="on", issue_tracking="on")
        init_git_remote(self.workspace)
        mock_github = MockGitHub()
        mock_github.statuses_available = False
        with ServerFixture(mock_github) as server:
            self.env["FREE_TIME_GITHUB_API_BASE"] = server.base
            result = self.run_script("issue_status.py", ["7", "Done"])
            self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
            self.assertIn("Issue statuses are not available", result.stdout)
            self.assertIn("Close the issue normally", result.stdout)
            self.assertEqual(mock_github.patches, [])

    def test_comment_dry_run_and_off(self):
        write_rules(self.workspace, version_control="on", issue_tracking="on")
        init_git_remote(self.workspace)
        mock_github = MockGitHub()
        with ServerFixture(mock_github) as server:
            self.env["FREE_TIME_GITHUB_API_BASE"] = server.base
            dry = self.run_script(
                "issue_comment.py",
                ["--dry-run", "7"],
                stdin="The climate note can stay open.\n",
            )
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertIn("The climate note can stay open.", dry.stdout)
            self.assertIn(f"— {SIGNATURE}", dry.stdout)
            self.assertIn("dry-run: comment not posted", dry.stdout)
            self.assertEqual(mock_github.comments, [])

            posted = self.run_script(
                "issue_comment.py",
                ["7"],
                stdin="The climate note can stay open.\n",
            )
            self.assertEqual(posted.returncode, 0, posted.stderr)
            self.assertEqual(len(mock_github.comments), 1)
            self.assertIn(SIGNATURE, mock_github.comments[0]["body"])
            self.assertNotIn(TOKEN_VALUE, posted.stdout + posted.stderr)


class ReadmeTests(unittest.TestCase):
    def make_workspace(self, tracking: str | None) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        workspace = Path(tmp.name)
        for name in ("RULES.md", "questions.md", "log.md", "usage.csv", ".gitignore"):
            shutil.copy(ASSETS / name, workspace / name)
        copy_runtime_scripts(workspace)
        if tracking is None:
            text = (workspace / "RULES.md").read_text(encoding="utf-8")
            stripped = []
            for line in text.splitlines():
                if line.startswith(
                    (
                        "version_control:",
                        "issue_tracking:",
                        "github_repo:",
                        "github_branch:",
                        "github_token_env:",
                        "agent_signature:",
                    )
                ):
                    continue
                stripped.append(line)
            (workspace / "RULES.md").write_text("\n".join(stripped) + "\n", encoding="utf-8")
        elif tracking == "on":
            write_rules(workspace, version_control="on", issue_tracking="on")
            init_git_remote(workspace)
        return workspace

    def test_off_or_missing_matches_baseline_and_makes_no_network_calls(self):
        baseline_script = Path("/tmp/build_readme.py.baseline")
        self.assertTrue(baseline_script.is_file())
        for tracking in ("off", None):
            workspace = self.make_workspace(tracking)
            (workspace / "climate-systems.md").write_text(
                "# Climate notes\n\nA short synthesis.\n", encoding="utf-8"
            )
            with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network call")):
                readme = build_readme.build_readme(workspace)
            baseline_ws = Path(tempfile.mkdtemp())
            self.addCleanup(lambda p=baseline_ws: shutil.rmtree(p, ignore_errors=True))
            for item in workspace.iterdir():
                if item.name == "scripts":
                    (baseline_ws / "scripts").mkdir()
                    shutil.copy(baseline_script, baseline_ws / "scripts" / "build_readme.py")
                elif item.is_file():
                    shutil.copy(item, baseline_ws / item.name)
            subprocess.run(
                [sys.executable, str(baseline_ws / "scripts" / "build_readme.py"), str(baseline_ws)],
                check=True,
                capture_output=True,
            )
            expected = (baseline_ws / "README.md").read_text(encoding="utf-8")
            self.assertEqual(readme, expected)
            self.assertNotIn("## Open questions", readme)

    def test_open_questions_lists_issues_and_skips_pull_requests(self):
        workspace = self.make_workspace("on")
        mock_github = MockGitHub()
        env = {TOKEN_ENV: TOKEN_VALUE}
        with ServerFixture(mock_github) as server:
            env["FREE_TIME_GITHUB_API_BASE"] = server.base
            with mock.patch.dict(os.environ, env, clear=False):
                readme = build_readme.build_readme(workspace)
        self.assertIn("## Open questions", readme)
        self.assertIn("#7 Which climate note should stay open?", readme)
        self.assertNotIn("A pull request", readme)
        self.assertNotIn(TOKEN_VALUE, readme)

    def test_github_failure_links_to_issues_page(self):
        workspace = self.make_workspace("on")
        env = {TOKEN_ENV: TOKEN_VALUE, "FREE_TIME_GITHUB_API_BASE": "http://127.0.0.1:1"}
        with mock.patch.dict(os.environ, env, clear=False):
            readme = build_readme.build_readme(workspace)
        self.assertIn("## Open questions", readme)
        self.assertIn("https://github.com/example/notes/issues", readme)
        self.assertIn("could not be read", readme)


class SampleWorkspaceTests(unittest.TestCase):
    def test_starter_workspace_with_both_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            for path in ASSETS.iterdir():
                if path.name == "ISSUE_TEMPLATE.md":
                    continue
                shutil.copy(path, workspace / path.name)
            copy_runtime_scripts(workspace)
            subprocess.run(
                [sys.executable, str(workspace / "scripts" / "build_readme.py"), str(workspace)],
                check=True,
                capture_output=True,
            )
            readme = (workspace / "README.md").read_text(encoding="utf-8")
            baseline = Path("/tmp/free-time-baseline/README.md").read_text(encoding="utf-8")
            self.assertEqual(readme, baseline)
            self.assertNotIn("## Open questions", readme)
            settings = free_time_settings.load_settings(workspace)
            self.assertEqual(settings.version_control, "off")
            self.assertEqual(settings.issue_tracking, "off")


class InProcessScriptTests(unittest.TestCase):
    def test_comment_signed_body(self):
        body = issue_comment.signed_body("Hello", SIGNATURE)
        self.assertTrue(body.endswith(f"— {SIGNATURE}\n"))
        again = issue_comment.signed_body(body, SIGNATURE)
        self.assertEqual(again.count(SIGNATURE), 1)


if __name__ == "__main__":
    unittest.main()
