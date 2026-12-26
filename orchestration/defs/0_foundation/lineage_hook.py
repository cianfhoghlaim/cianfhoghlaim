"""Correlated run-lineage recorder for Dagster + DLT + Observability.

Emits one compact row per run into ``pipeline_run_lineage`` joining:
  - ``dagster_run_id``
  - ``dlt_load_id``
  - ``asset_key``
  - ``lakehouse_mode`` (``local`` | ``ducklake`` | ``motherduck``)
  - ``sensitivity_tier`` (``public`` | ``private`` | ``vault``)
  - ``row_count`` & ``schema_sha256``
  - optional ``mlflow_run_id`` / ``langfuse_trace_id`` / ``otel_trace_id``

Deliberately omits ``from __future__ import annotations`` so Dagster 1.13
inspects real parameter annotations if wrapped in hooks/assets.
"""

import datetime as dt
from pathlib import Path
from typing import Any

import duckdb

_CREATE_LINEAGE_SQL = """
CREATE TABLE IF NOT EXISTS pipeline_run_lineage (
    dagster_run_id VARCHAR NOT NULL,
    asset_key VARCHAR NOT NULL,
    dlt_load_id VARCHAR NOT NULL DEFAULT '',
    lakehouse_mode VARCHAR NOT NULL,
    sensitivity_tier VARCHAR NOT NULL,
    row_count BIGINT NOT NULL DEFAULT 0,
    schema_sha256 VARCHAR NOT NULL DEFAULT '',
    mlflow_run_id VARCHAR,
    langfuse_trace_id VARCHAR,
    otel_trace_id VARCHAR,
    status VARCHAR NOT NULL,
    recorded_at TIMESTAMP NOT NULL,
    PRIMARY KEY (dagster_run_id, asset_key)
)
"""


def record_pipeline_lineage(
    duckdb_path: str | Path,
    *,
    dagster_run_id: str,
    asset_key: str,
    lakehouse_mode: str,
    sensitivity_tier: str,
    status: str = "completed",
    dlt_load_id: str = "",
    row_count: int = 0,
    schema_sha256: str = "",
    mlflow_run_id: str | None = None,
    langfuse_trace_id: str | None = None,
    otel_trace_id: str | None = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Upsert one correlated run-lineage record into DuckDB/DuckLake."""
    ts = (now or dt.datetime.now(dt.UTC)).replace(tzinfo=None)
    con = duckdb.connect(str(duckdb_path))
    try:
        con.execute(_CREATE_LINEAGE_SQL)
        con.execute(
            """
            INSERT OR REPLACE INTO pipeline_run_lineage (
                dagster_run_id, asset_key, dlt_load_id, lakehouse_mode,
                sensitivity_tier, row_count, schema_sha256,
                mlflow_run_id, langfuse_trace_id, otel_trace_id,
                status, recorded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                dagster_run_id,
                asset_key,
                dlt_load_id,
                lakehouse_mode,
                sensitivity_tier,
                row_count,
                schema_sha256,
                mlflow_run_id,
                langfuse_trace_id,
                otel_trace_id,
                status,
                ts,
            ],
        )
    finally:
        con.close()

    return {
        "dagster_run_id": dagster_run_id,
        "asset_key": asset_key,
        "dlt_load_id": dlt_load_id,
        "lakehouse_mode": lakehouse_mode,
        "sensitivity_tier": sensitivity_tier,
        "otel_cloud_export_allowed": sensitivity_tier == "public",
        "status": status,
        "recorded_at": ts.isoformat() + "Z",
    }
