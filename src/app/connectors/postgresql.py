from __future__ import annotations

from typing import Any, Dict

import psycopg

from src.app.sql_safety import add_limit_if_missing, ensure_readonly_sql


class PostgresClient:
    def __init__(self, dsn: str, statement_timeout_ms: int):
        self._dsn = dsn
        self._statement_timeout_ms = statement_timeout_ms

    def run_query(self, sql: str, max_rows: int) -> Dict[str, Any]:
        if not self._dsn:
            raise RuntimeError("Postgres not configured. Set PG_DSN.")

        sql = add_limit_if_missing(ensure_readonly_sql(sql), max_rows)

        with psycopg.connect(self._dsn, autocommit=True) as conn:
            with conn.cursor() as cur:
                cur.execute(f"SET statement_timeout = {int(self._statement_timeout_ms)}")
                cur.execute(sql)
                cols = [d.name for d in cur.description] if cur.description else []
                rows = cur.fetchmany(max_rows)
                return {"columns": cols, "rows": rows, "rowCount": len(rows)}
