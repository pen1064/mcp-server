from __future__ import annotations

from typing import Any, Dict, Optional

from mcp.server.fastmcp import FastMCP

from src.app.config import load_config
from src.app.connectors import (
    AthenaClient,
    GitHubActionsClient,
    GitHubClient,
    LeanIXClient,
    PostgresClient,
)

CFG = load_config()

mcp = FastMCP("Enterprise Integrations MCP", json_response=True)

GH = GitHubClient(CFG.github_token, CFG.github_api_base, CFG.github_api_version)
GHA = GitHubActionsClient(CFG.github_token, CFG.github_api_base, CFG.github_api_version)
LX = LeanIXClient(CFG.leanix_base_url, CFG.leanix_api_token)
ATH = AthenaClient(CFG.aws_region, CFG.athena_output_location, CFG.athena_workgroup)
PG = PostgresClient(CFG.pg_dsn, CFG.pg_statement_timeout_ms)


def _normalized_pr_response(pr: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
    if pr is None:
        return None
    return GH.normalize_pull_request(pr)


@mcp.tool()
def getPullRequests(owner: str, repo: str, state: str = "open") -> Any:
    """GitHub connector: list pull requests for a repository."""
    pulls = GH.list_pull_requests(owner=owner, repo=repo, state=state)
    if not isinstance(pulls, list):
        return pulls
    return [GH.normalize_pull_request(pr) if isinstance(pr, dict) else pr for pr in pulls]


@mcp.tool()
def getPullRequestIfExists(owner: str, repo: str, pullNumber: int) -> Dict[str, Any]:
    """GitHub connector: check whether a PR exists and return it when found."""
    pr = GH.get_pull_request(owner=owner, repo=repo, pull_number=pullNumber)
    return {"exists": pr is not None, "pullRequest": _normalized_pr_response(pr)}


@mcp.tool()
def createPullRequest(
    owner: str,
    repo: str,
    title: str,
    head: str,
    base: str,
    body: Optional[str] = None,
    draft: bool = False,
    maintainerCanModify: bool = True,
) -> Dict[str, Any]:
    """GitHub connector: create a pull request in a repository."""
    pr = GH.create_pull_request(
        owner=owner,
        repo=repo,
        title=title,
        head=head,
        base=base,
        body=body,
        draft=draft,
        maintainer_can_modify=maintainerCanModify,
    )
    return GH.normalize_pull_request(pr)


@mcp.tool()
def ensurePullRequest(
    owner: str,
    repo: str,
    title: str,
    head: str,
    base: str,
    body: Optional[str] = None,
    draft: bool = False,
    maintainerCanModify: bool = True,
) -> Dict[str, Any]:
    """GitHub connector: get existing open PR by head/base or create one if absent."""
    result = GH.ensure_pull_request(
        owner=owner,
        repo=repo,
        title=title,
        head=head,
        base=base,
        body=body,
        draft=draft,
        maintainer_can_modify=maintainerCanModify,
    )
    return {
        "created": result["created"],
        "pullRequest": _normalized_pr_response(result.get("pullRequest")),
    }


@mcp.tool()
def triggerWorkflow(
    owner: str,
    repo: str,
    workflow_id: str,
    ref: str,
    inputs: Optional[Dict[str, str]] = None,
) -> Any:
    """GitHub Actions connector: trigger workflow_dispatch."""
    return GHA.dispatch_workflow(
        owner=owner,
        repo=repo,
        workflow_id=workflow_id,
        ref=ref,
        inputs=inputs,
    )


@mcp.tool()
def getLeanixApplications(pageSize: int = 100, page: int = 1) -> Any:
    """LeanIX connector: list applications from Pathfinder REST."""
    return LX.get_applications(page_size=pageSize, page=page)


@mcp.tool()
def runLeanixGraphql(query: str, variables: Optional[Dict[str, Any]] = None) -> Any:
    """LeanIX connector: run Pathfinder GraphQL query."""
    return LX.graphql(query=query, variables=variables)


@mcp.tool()
def runAthenaQuery(database: str, query: str) -> Any:
    """Athena connector: run read-only query (SELECT/WITH only)."""
    return ATH.run_query(sql=query, database=database, result_limit=2000)


@mcp.tool()
def runPostgresQuery(query: str) -> Any:
    """PostgreSQL connector: run read-only query (SELECT/WITH only)."""
    return PG.run_query(sql=query, max_rows=CFG.pg_max_rows)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
