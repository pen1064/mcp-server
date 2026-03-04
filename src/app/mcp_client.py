from __future__ import annotations

import itertools
import time
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

import httpx


class MCPClientError(RuntimeError):
    """Raised when an MCP request fails."""


@dataclass(frozen=True)
class MCPClientConfig:
    """Runtime configuration for MCP client calls."""

    server_url: str
    timeout_seconds: float = 30.0
    max_retries: int = 2
    retry_backoff_seconds: float = 0.5
    user_agent: str = "mcp-client/1.0"


class MCPClient:
    """Production-oriented MCP JSON-RPC client.

    Supports the two common operations most apps need:
    - discover_tools(): retrieve list of available tools from server.
    - call_tool(): invoke a specific tool with arguments.

    The class keeps a reusable HTTP connection pool and handles retries for
    transient network/5xx failures.
    """

    def __init__(self, config: MCPClientConfig, *, headers: Optional[Dict[str, str]] = None):
        self._config = config
        merged_headers = {
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "User-Agent": config.user_agent,
        }
        if headers:
            merged_headers.update(headers)

        self._http = httpx.Client(
            timeout=config.timeout_seconds,
            headers=merged_headers,
        )
        self._id_counter = itertools.count(1)

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "MCPClient":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def discover_tools(self) -> List[Dict[str, Any]]:
        """Return available server tools from tools/list."""
        payload = self._request("tools/list", params={})
        tools = payload.get("tools")
        if not isinstance(tools, list):
            raise MCPClientError("Invalid tools/list response: 'tools' must be an array")
        return tools

    def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Call one MCP tool by name and argument payload."""
        if not name.strip():
            raise ValueError("Tool name must be non-empty")

        params = {
            "name": name,
            "arguments": arguments or {},
        }
        payload = self._request("tools/call", params=params)
        if not isinstance(payload, dict):
            raise MCPClientError("Invalid tools/call response payload")
        return payload

    def call_tools(self, calls: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Sequential convenience wrapper for multiple tool calls."""
        results: List[Dict[str, Any]] = []
        for call in calls:
            tool_name = str(call.get("name", ""))
            args = call.get("arguments")
            if args is not None and not isinstance(args, dict):
                raise ValueError(f"arguments for tool '{tool_name}' must be an object")
            results.append(self.call_tool(tool_name, args))
        return results

    def _request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        request_id = next(self._id_counter)
        body = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params,
        }

        attempts = self._config.max_retries + 1
        for attempt in range(1, attempts + 1):
            try:
                resp = self._http.post(self._config.server_url, json=body)
                resp.raise_for_status()
                data = resp.json()

                if "error" in data:
                    error = data["error"]
                    code = error.get("code")
                    message = error.get("message", "Unknown MCP error")
                    raise MCPClientError(f"MCP error ({code}): {message}")

                if data.get("id") != request_id:
                    raise MCPClientError(
                        f"Unexpected response id {data.get('id')} for request {request_id}"
                    )

                if "result" not in data or not isinstance(data["result"], dict):
                    raise MCPClientError("Invalid MCP response: missing object 'result'")

                return data["result"]

            except (httpx.TimeoutException, httpx.NetworkError, httpx.HTTPStatusError) as exc:
                if attempt >= attempts:
                    raise MCPClientError(f"Request to MCP server failed: {exc}") from exc
                sleep_for = self._config.retry_backoff_seconds * attempt
                time.sleep(sleep_for)

        raise MCPClientError("Unexpected client retry loop termination")
