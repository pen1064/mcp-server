from __future__ import annotations

import re

FORBIDDEN_SQL = re.compile(
    r"\b(insert|update|delete|drop|alter|truncate|create|grant|revoke|copy|vacuum|analyze)\b",
    re.IGNORECASE,
)


def single_statement(sql: str) -> bool:
    parts = [p.strip() for p in sql.strip().split(";") if p.strip()]
    return len(parts) == 1


def ensure_readonly_sql(sql: str) -> str:
    if not single_statement(sql):
        raise ValueError("Only single-statement queries are allowed.")
    if FORBIDDEN_SQL.search(sql):
        raise ValueError("Only read-only queries are allowed (SELECT/WITH).")
    if not re.match(r"^\s*(select|with)\b", sql, re.IGNORECASE):
        raise ValueError("Query must start with SELECT or WITH.")
    return sql.strip()


def add_limit_if_missing(sql: str, limit: int) -> str:
    if re.search(r"\blimit\s+\d+\b", sql, re.IGNORECASE):
        return sql
    return f"{sql}\nLIMIT {int(limit)}"
