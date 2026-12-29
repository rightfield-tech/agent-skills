#!/usr/bin/env python3
"""Minimal GitHub REST and GraphQL client using only the Python standard library.

The token is sent only in the Authorization header. Callers must never print
request headers or the token.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

API_VERSION = "2026-03-10"
DEFAULT_API_BASE = "https://api.github.com"
USER_AGENT = "free-time-skill"

UrlOpen = Callable[..., Any]


class GitHubError(Exception):
    def __init__(self, message: str, status: int | None = None, body: Any = None):
        super().__init__(message)
        self.status = status
        self.body = body


def api_base() -> str:
    override = os.environ.get("FREE_TIME_GITHUB_API_BASE", "").strip()
    if override:
        return override.rstrip("/")
    return DEFAULT_API_BASE


def graphql_url() -> str:
    base = api_base()
    if base.endswith("/api/v3"):
        return base[: -len("/api/v3")] + "/api/graphql"
    if base == DEFAULT_API_BASE:
        return "https://api.github.com/graphql"
    return base.rstrip("/") + "/graphql"


class GitHubClient:
    def __init__(self, token: str | None = None, urlopen: UrlOpen | None = None):
        self._token = token or ""
        self._urlopen = urlopen or urllib.request.urlopen

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        query: dict[str, str] | None = None,
    ) -> Any:
        url = path if path.startswith("http") else api_base() + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        data = None
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": API_VERSION,
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with self._urlopen(request, timeout=30) as response:
                raw = response.read()
                if not raw:
                    return None
                return json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as error:
            body: Any
            try:
                body = json.loads(error.read().decode("utf-8"))
            except Exception:
                body = None
            raise GitHubError(
                f"GitHub API {method} failed with HTTP {error.code}",
                status=error.code,
                body=body,
            ) from None
        except urllib.error.URLError as error:
            raise GitHubError(f"GitHub API {method} failed: {error.reason}") from None

    def graphql(self, query: str, variables: dict[str, Any] | None = None) -> Any:
        payload = {"query": query, "variables": variables or {}}
        url = graphql_url()
        data = json.dumps(payload).encode("utf-8")
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        request = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with self._urlopen(request, timeout=30) as response:
                raw = response.read()
                parsed = json.loads(raw.decode("utf-8")) if raw else {}
        except urllib.error.HTTPError as error:
            raise GitHubError(
                f"GitHub GraphQL failed with HTTP {error.code}",
                status=error.code,
            ) from None
        except urllib.error.URLError as error:
            raise GitHubError(f"GitHub GraphQL failed: {error.reason}") from None
        if parsed.get("errors"):
            raise GitHubError("GitHub GraphQL returned errors", body=parsed.get("errors"))
        return parsed.get("data")

    def get_issue(self, owner: str, repo: str, number: int) -> dict[str, Any]:
        issue = self.request("GET", f"/repos/{owner}/{repo}/issues/{number}")
        if not isinstance(issue, dict):
            raise GitHubError("GitHub returned an unexpected issue payload")
        return issue

    def list_open_issues(self, owner: str, repo: str) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        page = 1
        while True:
            batch = self.request(
                "GET",
                f"/repos/{owner}/{repo}/issues",
                query={"state": "open", "per_page": "100", "page": str(page)},
            )
            if not isinstance(batch, list):
                raise GitHubError("GitHub returned an unexpected issues payload")
            items.extend(item for item in batch if isinstance(item, dict))
            if len(batch) < 100:
                break
            page += 1
        return items

    def list_planning_statuses(self, owner: str, repo: str) -> list[dict[str, Any]] | None:
        """Return REST planning statuses, or None when the repo has none."""
        try:
            payload = self.request("GET", f"/repos/{owner}/{repo}/planning-statuses")
        except GitHubError as error:
            if error.status == 404:
                return self._graphql_planning_statuses(owner, repo)
            raise
        if not isinstance(payload, list):
            raise GitHubError("GitHub returned an unexpected planning-statuses payload")
        statuses = []
        for item in payload:
            if isinstance(item, dict) and item.get("name"):
                statuses.append(
                    {
                        "id": item.get("id"),
                        "name": str(item["name"]),
                        "category": item.get("category"),
                        "source": "rest",
                    }
                )
        if statuses:
            return statuses
        return self._graphql_planning_statuses(owner, repo)

    def _graphql_planning_statuses(
        self, owner: str, repo: str
    ) -> list[dict[str, Any]] | None:
        query = """
        query($owner: String!, $name: String!) {
          repository(owner: $owner, name: $name) {
            planningStatuses(first: 50) {
              nodes { id name }
            }
          }
        }
        """
        try:
            data = self.graphql(query, {"owner": owner, "name": repo})
        except GitHubError:
            data = None
        nodes = (
            ((data or {}).get("repository") or {}).get("planningStatuses") or {}
        ).get("nodes")
        statuses = _graphql_status_nodes(nodes)
        if statuses:
            return statuses

        for kind in ("organization", "user"):
            owner_query = f"""
            query($login: String!) {{
              {kind}(login: $login) {{
                planningStatuses(first: 50) {{
                  nodes {{ id name }}
                }}
              }}
            }}
            """
            try:
                owner_data = self.graphql(owner_query, {"login": owner})
            except GitHubError:
                continue
            owner_nodes = (
                ((owner_data or {}).get(kind) or {}).get("planningStatuses") or {}
            ).get("nodes")
            statuses = _graphql_status_nodes(owner_nodes)
            if statuses:
                return statuses
        return None

    def set_issue_status(
        self,
        owner: str,
        repo: str,
        number: int,
        status: dict[str, Any],
        issue: dict[str, Any],
    ) -> dict[str, Any]:
        name = str(status["name"])
        if status.get("source") == "graphql" and status.get("id"):
            node_id = issue.get("node_id")
            if not node_id:
                refreshed = self.get_issue(owner, repo, number)
                node_id = refreshed.get("node_id")
            mutation = """
            mutation($id: ID!, $statusId: ID!) {
              updateIssue(input: {id: $id, statusId: $statusId}) {
                issue { state status { name } }
              }
            }
            """
            data = self.graphql(
                mutation, {"id": node_id, "statusId": status["id"]}
            )
            updated = ((data or {}).get("updateIssue") or {}).get("issue") or {}
            return {
                "state": updated.get("state") or issue.get("state"),
                "status": (updated.get("status") or {}).get("name") or name,
            }

        updated = self.request(
            "PATCH",
            f"/repos/{owner}/{repo}/issues/{number}",
            payload={"status": name},
        )
        if not isinstance(updated, dict):
            raise GitHubError("GitHub returned an unexpected update payload")
        current = updated.get("status")
        current_name = current.get("name") if isinstance(current, dict) else None
        if current_name != name:
            # REST ignores status when the repository does not support it.
            graphql_statuses = self._graphql_planning_statuses(owner, repo)
            match = match_status(name, graphql_statuses or [])
            if match and match.get("source") == "graphql":
                return self.set_issue_status(owner, repo, number, match, updated)
        return {
            "state": updated.get("state"),
            "status": current_name,
        }

    def create_comment(
        self, owner: str, repo: str, number: int, body: str
    ) -> dict[str, Any]:
        created = self.request(
            "POST",
            f"/repos/{owner}/{repo}/issues/{number}/comments",
            payload={"body": body},
        )
        if not isinstance(created, dict):
            raise GitHubError("GitHub returned an unexpected comment payload")
        return created


def _graphql_status_nodes(nodes: Any) -> list[dict[str, Any]]:
    statuses = []
    if not isinstance(nodes, list):
        return statuses
    for item in nodes:
        if isinstance(item, dict) and item.get("name"):
            statuses.append(
                {
                    "id": item.get("id"),
                    "name": str(item["name"]),
                    "category": item.get("category"),
                    "source": "graphql",
                }
            )
    return statuses


def match_status(requested: str, statuses: list[dict[str, Any]]) -> dict[str, Any] | None:
    needle = requested.strip()
    for item in statuses:
        if item.get("name") == needle:
            return item
    lowered = needle.lower()
    matches = [item for item in statuses if str(item.get("name", "")).lower() == lowered]
    if len(matches) == 1:
        return matches[0]
    return None


def status_names(statuses: list[dict[str, Any]]) -> list[str]:
    return [str(item["name"]) for item in statuses if item.get("name")]


def is_pull_request(item: dict[str, Any]) -> bool:
    return "pull_request" in item
