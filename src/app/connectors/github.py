from __future__ import annotations

from typing import Any, Optional

import httpx


class GitHubClientError(RuntimeError):
    """Raised when GitHub operations fail with a domain-relevant error."""


class GitHubClient:
    def __init__(self, token: str, api_base: str, api_version: str):
        self._token = token
        self._client = httpx.Client(
            base_url=api_base,
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": api_version,
            },
            timeout=30.0,
        )

    def _auth_headers(self) -> dict[str, str]:
        if not self._token:
            raise RuntimeError("GitHub not configured. Set GITHUB_TOKEN.")
        return {"Authorization": f"Bearer {self._token}"}

    @staticmethod
    def _require_non_empty(name: str, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError(f"{name} must be non-empty")
        return normalized

    @staticmethod
    def normalize_pull_request(pr: dict[str, Any]) -> dict[str, Any]:
        return {
            "number": pr.get("number"),
            "title": pr.get("title"),
            "state": pr.get("state"),
            "url": pr.get("html_url") or pr.get("url"),
            "head": (pr.get("head") or {}).get("ref") if isinstance(pr.get("head"), dict) else None,
            "base": (pr.get("base") or {}).get("ref") if isinstance(pr.get("base"), dict) else None,
            "raw": pr,
        }

    def _raise_domain_error(self, resp: Any, context: str) -> None:
        status_code = getattr(resp, "status_code", None)
        if status_code in (401, 403):
            raise GitHubClientError(f"{context}: missing or insufficient GitHub permissions")
        if status_code == 422:
            raise GitHubClientError(f"{context}: invalid input (branch/repo/title may be invalid)")
        if status_code == 404:
            raise GitHubClientError(f"{context}: repository or resource not found")
        raise GitHubClientError(f"{context}: GitHub API request failed")

    def list_pull_requests(self, owner: str, repo: str, state: str = "open") -> Any:
        owner = self._require_non_empty("owner", owner)
        repo = self._require_non_empty("repo", repo)
        r = self._client.get(
            f"/repos/{owner}/{repo}/pulls",
            params={"state": state},
            headers=self._auth_headers(),
        )
        r.raise_for_status()
        return r.json()

    def get_pull_request(self, owner: str, repo: str, pull_number: int) -> Optional[dict[str, Any]]:
        owner = self._require_non_empty("owner", owner)
        repo = self._require_non_empty("repo", repo)
        r = self._client.get(
            f"/repos/{owner}/{repo}/pulls/{int(pull_number)}",
            headers=self._auth_headers(),
        )
        if r.status_code == 404:
            return None
        try:
            r.raise_for_status()
        except Exception as exc:
            self._raise_domain_error(r, "Get pull request")
            raise GitHubClientError("Get pull request failed") from exc
        data = r.json()
        if not isinstance(data, dict):
            raise RuntimeError("Unexpected GitHub response for pull request")
        return data

    def find_pull_request(
        self,
        owner: str,
        repo: str,
        *,
        head: str,
        base: str,
        state: str = "open",
    ) -> Optional[dict[str, Any]]:
        owner = self._require_non_empty("owner", owner)
        repo = self._require_non_empty("repo", repo)
        head = self._require_non_empty("head", head)
        base = self._require_non_empty("base", base)

        r = self._client.get(
            f"/repos/{owner}/{repo}/pulls",
            params={"state": state, "head": head, "base": base},
            headers=self._auth_headers(),
        )
        try:
            r.raise_for_status()
        except Exception as exc:
            self._raise_domain_error(r, "Find pull request")
            raise GitHubClientError("Find pull request failed") from exc

        data = r.json()
        if not isinstance(data, list):
            raise RuntimeError("Unexpected GitHub response while searching pull requests")
        return data[0] if data else None

    def create_pull_request(
        self,
        owner: str,
        repo: str,
        title: str,
        head: str,
        base: str,
        body: Optional[str] = None,
        draft: bool = False,
        maintainer_can_modify: bool = True,
    ) -> dict[str, Any]:
        owner = self._require_non_empty("owner", owner)
        repo = self._require_non_empty("repo", repo)
        title = self._require_non_empty("title", title)
        head = self._require_non_empty("head", head)
        base = self._require_non_empty("base", base)

        payload: dict[str, Any] = {
            "title": title,
            "head": head,
            "base": base,
            "draft": draft,
            "maintainer_can_modify": maintainer_can_modify,
        }
        if body is not None:
            payload["body"] = body

        r = self._client.post(
            f"/repos/{owner}/{repo}/pulls",
            json=payload,
            headers=self._auth_headers(),
        )
        try:
            r.raise_for_status()
        except Exception as exc:
            self._raise_domain_error(r, "Create pull request")
            raise GitHubClientError("Create pull request failed") from exc
        data = r.json()
        if not isinstance(data, dict):
            raise RuntimeError("Unexpected GitHub response for pull request creation")
        return data

    def ensure_pull_request(
        self,
        owner: str,
        repo: str,
        title: str,
        head: str,
        base: str,
        body: Optional[str] = None,
        draft: bool = False,
        maintainer_can_modify: bool = True,
    ) -> dict[str, Any]:
        existing = self.find_pull_request(owner=owner, repo=repo, head=head, base=base, state="open")
        if existing is not None:
            return {"created": False, "pullRequest": existing}

        created = self.create_pull_request(
            owner=owner,
            repo=repo,
            title=title,
            head=head,
            base=base,
            body=body,
            draft=draft,
            maintainer_can_modify=maintainer_can_modify,
        )
        return {"created": True, "pullRequest": created}
