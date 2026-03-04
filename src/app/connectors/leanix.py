from __future__ import annotations

import time
from typing import Any, Dict, Optional

import httpx


class LeanIXClient:
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token
        self._http = httpx.Client(timeout=30.0)
        self._access_token: Optional[str] = None
        self._access_token_expiry: float = 0.0

    def _token_url(self) -> str:
        return f"{self.base_url}/services/mtm/v1/oauth2/token"

    def _get_token(self) -> str:
        now = time.time()
        if self._access_token and now < (self._access_token_expiry - 30):
            return self._access_token

        if not self.base_url or not self.api_token:
            raise RuntimeError("LeanIX not configured. Set LEANIX_BASE_URL and LEANIX_API_TOKEN.")

        r = self._http.post(
            self._token_url(),
            data={"grant_type": "client_credentials"},
            auth=("apitoken", self.api_token),
        )
        r.raise_for_status()
        data = r.json()
        self._access_token = data["access_token"]
        self._access_token_expiry = now + float(data.get("expires_in", 3600))
        return self._access_token

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._get_token()}", "Accept": "application/json"}

    def get_applications(self, page_size: int = 100, page: int = 1) -> Any:
        url = f"{self.base_url}/services/pathfinder/v1/applications"
        r = self._http.get(url, headers=self._headers(), params={"pageSize": page_size, "page": page})
        r.raise_for_status()
        return r.json()

    def graphql(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Any:
        url = f"{self.base_url}/services/pathfinder/v1/graphql"
        r = self._http.post(url, headers=self._headers(), json={"query": query, "variables": variables or {}})
        r.raise_for_status()
        return r.json()
