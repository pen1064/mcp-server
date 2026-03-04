from types import SimpleNamespace

import pytest

from src.app.connectors.athena import AthenaClient
from src.app.connectors.github import GitHubClient, GitHubClientError
from src.app.connectors.github_actions import GitHubActionsClient
from src.app.connectors.leanix import LeanIXClient
from src.app.connectors.postgresql import PostgresClient


class DummyResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = {} if payload is None else payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"http {self.status_code}")

    def json(self):
        return self._payload


class DummyHTTPClient:
    def __init__(self, *, get_responses=None, post_responses=None):
        self.get_responses = list(get_responses or [DummyResponse(payload={"ok": True})])
        self.post_responses = list(post_responses or [DummyResponse(payload={"ok": True})])
        self.last = None

    def get(self, *args, **kwargs):
        self.last = ("get", args, kwargs)
        return self.get_responses.pop(0)

    def post(self, *args, **kwargs):
        self.last = ("post", args, kwargs)
        return self.post_responses.pop(0)


def test_github_list_pull_requests_requires_token():
    client = GitHubClient("", "https://api.github.com", "2022-11-28")
    with pytest.raises(RuntimeError):
        client.list_pull_requests("o", "r")


def test_github_list_pull_requests_success():
    client = GitHubClient("tok", "https://api.github.com", "2022-11-28")
    client._client = DummyHTTPClient(get_responses=[DummyResponse(payload=[{"id": 1}])])
    result = client.list_pull_requests("o", "r")
    assert result == [{"id": 1}]


def test_github_get_pull_request_found():
    client = GitHubClient("tok", "https://api.github.com", "2022-11-28")
    client._client = DummyHTTPClient(get_responses=[DummyResponse(payload={"number": 7})])
    result = client.get_pull_request("o", "r", 7)
    assert result == {"number": 7}


def test_github_get_pull_request_not_found():
    client = GitHubClient("tok", "https://api.github.com", "2022-11-28")
    client._client = DummyHTTPClient(
        get_responses=[DummyResponse(status_code=404, payload={"message": "Not Found"})]
    )
    result = client.get_pull_request("o", "r", 7)
    assert result is None


def test_github_create_pull_request_success():
    client = GitHubClient("tok", "https://api.github.com", "2022-11-28")
    http = DummyHTTPClient(post_responses=[DummyResponse(payload={"number": 12, "state": "open"})])
    client._client = http

    result = client.create_pull_request(
        owner="o",
        repo="r",
        title="My PR",
        head="feature-branch",
        base="main",
        body="description",
        draft=False,
        maintainer_can_modify=True,
    )

    assert result == {"number": 12, "state": "open"}
    method, _, kwargs = http.last
    assert method == "post"
    assert kwargs["json"]["title"] == "My PR"
    assert kwargs["json"]["head"] == "feature-branch"
    assert kwargs["json"]["base"] == "main"


def test_github_create_pull_request_raises_domain_error_on_422():
    client = GitHubClient("tok", "https://api.github.com", "2022-11-28")
    client._client = DummyHTTPClient(post_responses=[DummyResponse(status_code=422, payload={"message": "Validation Failed"})])

    with pytest.raises(GitHubClientError):
        client.create_pull_request("o", "r", "title", "head", "base")


def test_github_ensure_pull_request_returns_existing():
    client = GitHubClient("tok", "https://api.github.com", "2022-11-28")
    client._client = DummyHTTPClient(get_responses=[DummyResponse(payload=[{"number": 3, "state": "open"}])])

    result = client.ensure_pull_request(
        owner="o",
        repo="r",
        title="title",
        head="owner:feature",
        base="main",
    )

    assert result["created"] is False
    assert result["pullRequest"]["number"] == 3


def test_github_ensure_pull_request_creates_when_missing():
    client = GitHubClient("tok", "https://api.github.com", "2022-11-28")
    client._client = DummyHTTPClient(
        get_responses=[DummyResponse(payload=[])],
        post_responses=[DummyResponse(payload={"number": 9, "state": "open"})],
    )

    result = client.ensure_pull_request(
        owner="o",
        repo="r",
        title="title",
        head="owner:feature",
        base="main",
    )

    assert result["created"] is True
    assert result["pullRequest"]["number"] == 9


def test_github_validate_non_empty_fields():
    client = GitHubClient("tok", "https://api.github.com", "2022-11-28")
    with pytest.raises(ValueError):
        client.create_pull_request(" ", "r", "t", "h", "b")


def test_github_normalize_pull_request():
    normalized = GitHubClient.normalize_pull_request(
        {
            "number": 1,
            "title": "T",
            "state": "open",
            "html_url": "https://github.com/o/r/pull/1",
            "head": {"ref": "feature"},
            "base": {"ref": "main"},
        }
    )
    assert normalized["number"] == 1
    assert normalized["head"] == "feature"
    assert normalized["base"] == "main"


def test_github_actions_dispatch_success():
    client = GitHubActionsClient("tok", "https://api.github.com", "2022-11-28")
    client._client = DummyHTTPClient(post_responses=[DummyResponse(status_code=204)])
    result = client.dispatch_workflow("o", "r", "w", "main", {"k": "v"})
    assert result["status"] == "triggered"


def test_leanix_get_token_and_cache():
    client = LeanIXClient("https://leanix.example", "token")
    client._http = DummyHTTPClient(post_responses=[DummyResponse(payload={"access_token": "abc", "expires_in": 3600})])
    first = client._get_token()
    second = client._get_token()
    assert first == "abc"
    assert second == "abc"


def test_leanix_get_applications_uses_headers():
    client = LeanIXClient("https://leanix.example", "token")
    client._access_token = "abc"
    client._access_token_expiry = 9999999999
    http = DummyHTTPClient(get_responses=[DummyResponse(payload={"items": []})])
    client._http = http
    result = client.get_applications()
    assert result == {"items": []}
    assert http.last[0] == "get"


def test_postgres_requires_dsn():
    client = PostgresClient("", 10)
    with pytest.raises(RuntimeError):
        client.run_query("select 1", 10)


def test_athena_requires_output_location(monkeypatch):
    monkeypatch.setattr("src.app.connectors.athena.boto3.client", lambda *a, **k: SimpleNamespace())
    client = AthenaClient("us-east-1", "", None)
    with pytest.raises(RuntimeError):
        client.run_query("select 1", "db")


def test_athena_success(monkeypatch):
    class FakeAthena:
        def start_query_execution(self, **kwargs):
            return {"QueryExecutionId": "qid"}

        def get_query_execution(self, QueryExecutionId):
            return {"QueryExecution": {"Status": {"State": "SUCCEEDED"}}}

        def get_query_results(self, QueryExecutionId, MaxResults):
            return {"ResultSet": {"Rows": []}}

    monkeypatch.setattr("src.app.connectors.athena.boto3.client", lambda *a, **k: FakeAthena())
    client = AthenaClient("us-east-1", "s3://bucket/prefix", None)
    result = client.run_query("select 1", "db")
    assert result["state"] == "SUCCEEDED"
