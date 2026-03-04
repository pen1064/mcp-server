import pytest

from src.app.mcp_client import MCPClient, MCPClientConfig, MCPClientError


class FakeResponse:
    def __init__(self, payload, *, status_ok=True):
        self._payload = payload
        self._status_ok = status_ok

    def raise_for_status(self):
        if not self._status_ok:
            raise RuntimeError("bad status")

    def json(self):
        return self._payload


class FakeHTTPClient:
    def __init__(self, responses):
        self.responses = list(responses)

    def post(self, url, json):
        return self.responses.pop(0)

    def close(self):
        pass


def make_client_with_http(fake_http):
    cfg = MCPClientConfig(server_url="http://localhost")
    c = MCPClient(cfg)
    c._http = fake_http
    return c


def test_discover_tools_success():
    client = make_client_with_http(FakeHTTPClient([FakeResponse({"id": 1, "result": {"tools": [{"name": "x"}]}})]))
    assert client.discover_tools() == [{"name": "x"}]


def test_call_tool_requires_non_empty_name():
    client = make_client_with_http(FakeHTTPClient([]))
    with pytest.raises(ValueError):
        client.call_tool("  ")


def test_call_tool_success():
    client = make_client_with_http(FakeHTTPClient([FakeResponse({"id": 1, "result": {"content": []}})]))
    assert client.call_tool("abc") == {"content": []}


def test_call_tools_argument_type_validation():
    client = make_client_with_http(FakeHTTPClient([]))
    with pytest.raises(ValueError):
        client.call_tools([{"name": "x", "arguments": []}])


def test_request_invalid_result_structure_raises():
    client = make_client_with_http(FakeHTTPClient([FakeResponse({"id": 1, "result": "bad"})]))
    with pytest.raises(MCPClientError):
        client.call_tool("abc")
