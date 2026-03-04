from __future__ import annotations

from typing import Any, Dict, Optional

import httpx


class GitHubActionsClient:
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
            raise RuntimeError("GitHub Actions not configured. Set GITHUB_TOKEN.")
        return {"Authorization": f"Bearer {self._token}"}

    def dispatch_workflow(
        self,
        owner: str,
        repo: str,
        workflow_id: str,
        ref: str,
        inputs: Optional[Dict[str, str]] = None,
    ) -> Any:
        payload: Dict[str, Any] = {"ref": ref}
        if inputs:
            payload["inputs"] = inputs

        r = self._client.post(
            f"/repos/{owner}/{repo}/actions/workflows/{workflow_id}/dispatches",
            json=payload,
            headers=self._auth_headers(),
        )
        if r.status_code not in (204, 201, 200):
            r.raise_for_status()
        return {
            "status": "triggered",
            "owner": owner,
            "repo": repo,
            "workflow_id": workflow_id,
            "ref": ref,
        }
