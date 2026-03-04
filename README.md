# Enterprise Integrations MCP

Production-oriented MCP server and connector clients for GitHub, GitHub Actions, LeanIX, Athena, and PostgreSQL.

## Environment configuration

1. Copy `.env.example` to `.env`.
2. Fill in credentials and endpoints.
3. Start the app normally; `.env` is loaded automatically by `load_config()`.

Environment variables already present in the process take precedence over `.env` values.

## GitHub MCP workflow (production-friendly)

For pull-request automation, use:

- `getPullRequestIfExists` to check by PR number.
- `createPullRequest` to create a PR explicitly.
- `ensurePullRequest` for idempotent behavior (find open PR by `head` + `base`, create only when missing).

Tool responses are normalized for stability (`number`, `title`, `state`, `url`, `head`, `base`, plus `raw`).
