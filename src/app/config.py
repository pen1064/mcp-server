from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    github_token: str = ""
    github_api_base: str = "https://api.github.com"
    github_api_version: str = "2022-11-28"

    leanix_base_url: str = ""
    leanix_api_token: str = ""

    aws_region: str = "us-east-1"
    athena_output_location: str = ""
    athena_workgroup: Optional[str] = None

    pg_dsn: str = ""
    pg_statement_timeout_ms: int = 15000
    pg_max_rows: int = 2000


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _load_project_dotenv() -> None:
    env_file = _repo_root() / ".env"
    if env_file.exists():
        load_dotenv(dotenv_path=env_file, override=False)


def _parse_int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid integer for {name}: {raw!r}") from exc


def load_config() -> Config:
    _load_project_dotenv()

    return Config(
        github_token=os.getenv("GITHUB_TOKEN", "").strip(),
        github_api_base=os.getenv("GITHUB_API_BASE", "https://api.github.com").strip(),
        github_api_version=os.getenv("GITHUB_API_VERSION", "2022-11-28").strip(),
        leanix_base_url=os.getenv("LEANIX_BASE_URL", "").strip(),
        leanix_api_token=os.getenv("LEANIX_API_TOKEN", "").strip(),
        aws_region=os.getenv("AWS_REGION", "us-east-1").strip(),
        athena_output_location=os.getenv("ATHENA_OUTPUT_LOCATION", "").strip(),
        athena_workgroup=os.getenv("ATHENA_WORKGROUP", "").strip() or None,
        pg_dsn=os.getenv("PG_DSN", "").strip(),
        pg_statement_timeout_ms=_parse_int_env("PG_STATEMENT_TIMEOUT_MS", 15000),
        pg_max_rows=_parse_int_env("PG_MAX_ROWS", 2000),
    )
