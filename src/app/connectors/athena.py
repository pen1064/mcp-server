from __future__ import annotations

import time
from typing import Any, Dict, Optional

import boto3

from src.app.sql_safety import add_limit_if_missing, ensure_readonly_sql


class AthenaClient:
    def __init__(self, region: str, output_location: str, workgroup: Optional[str]):
        self._output_location = output_location
        self._workgroup = workgroup
        self._client = boto3.client("athena", region_name=region)

    def run_query(
        self,
        sql: str,
        database: str,
        *,
        result_limit: int = 2000,
        poll_seconds: float = 1.0,
        timeout_seconds: int = 60,
    ) -> Dict[str, Any]:
        sql = add_limit_if_missing(ensure_readonly_sql(sql), result_limit)
        if not self._output_location:
            raise RuntimeError("Missing ATHENA_OUTPUT_LOCATION (e.g. s3://bucket/prefix/)")

        start_kwargs: Dict[str, Any] = {
            "QueryString": sql,
            "QueryExecutionContext": {"Database": database},
            "ResultConfiguration": {"OutputLocation": self._output_location},
        }
        if self._workgroup:
            start_kwargs["WorkGroup"] = self._workgroup

        start = self._client.start_query_execution(**start_kwargs)
        qid = start["QueryExecutionId"]

        deadline = time.time() + timeout_seconds
        state = "RUNNING"
        qe: Dict[str, Any] = {}
        while time.time() < deadline:
            qe = self._client.get_query_execution(QueryExecutionId=qid)
            state = qe["QueryExecution"]["Status"]["State"]
            if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
                break
            time.sleep(poll_seconds)

        if state != "SUCCEEDED":
            return {"queryExecutionId": qid, "state": state, "details": qe}

        results = self._client.get_query_results(QueryExecutionId=qid, MaxResults=result_limit)
        return {"queryExecutionId": qid, "state": state, "results": results}
