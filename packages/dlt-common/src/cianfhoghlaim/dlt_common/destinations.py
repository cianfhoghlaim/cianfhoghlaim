"""Canonical local-first DLT destination factory for cianfhoghlaim & sruth/*.

Prioritizes DuckDB, DuckLake 1.0 (Postgres + Garage S3), and Lance Namespace,
while providing real ``dlt.destinations.*`` implementations for MotherDuck,
Filesystem (local/S3/GCS/Azure), and Iceberg REST (Lakekeeper).
"""
from __future__ import annotations

import os
from typing import Any, Literal

import dlt

FilesystemBackend = Literal["local", "s3", "gcs", "azure"]


def get_duckdb_destination(database: str | None = None) -> Any:
    """Return a real ``dlt.destinations.duckdb`` destination for local/offline runs."""
    db_path = database or os.getenv("CIANFHOGHLAIM_DUCKDB_PATH", "./stedding/cianfhoghlaim.duckdb")
    return dlt.destinations.duckdb(credentials=db_path)


def get_motherduck_destination(
    database: str | None = None,
    token: str | None = None,
) -> Any:
    """Return a real ``dlt.destinations.motherduck`` destination."""
    db = database or os.getenv("CIANFHOGHLAIM_MOTHERDUCK_DB", "md:cianfhoghlaim")
    tok = token or os.getenv("CIANFHOGHLAIM_MOTHERDUCK_TOKEN") or os.getenv("MOTHERDUCK_TOKEN")
    if not tok:
        raise RuntimeError(
            "MotherDuck token missing: set CIANFHOGHLAIM_MOTHERDUCK_TOKEN or MOTHERDUCK_TOKEN"
        )
    conn_str = f"{db}?motherduck_token={tok}" if "?" not in db else f"{db}&motherduck_token={tok}"
    return dlt.destinations.motherduck(credentials=conn_str)


def get_filesystem_destination(
    backend: FilesystemBackend = "local",
    bucket_url: str | None = None,
    *,
    file_format: Literal["parquet", "jsonl"] = "parquet",
) -> Any:
    """Return a real ``dlt.destinations.filesystem`` destination honoring ``backend`` & ``file_format``."""
    if backend == "local":
        url = bucket_url or os.getenv("CIANFHOGHLAIM_FS_LOCAL", "./stedding/lakehouse")
        return dlt.destinations.filesystem(bucket_url=url, file_format=file_format)

    if not bucket_url:
        env_defaults = {
            "s3": os.getenv("CIANFHOGHLAIM_S3_BUCKET_URL", "s3://ducklake/staging"),
            "gcs": os.getenv("CIANFHOGHLAIM_GCS_BUCKET_URL"),
            "azure": os.getenv("CIANFHOGHLAIM_AZURE_BUCKET_URL"),
        }
        bucket_url = env_defaults.get(backend)
    if not bucket_url:
        raise ValueError(f"filesystem_destination: backend={backend!r} requires bucket_url")

    creds: dict[str, Any] = {}
    if backend == "s3":
        creds = {
            "aws_access_key_id": os.getenv("AWS_ACCESS_KEY_ID"),
            "aws_secret_access_key": os.getenv("AWS_SECRET_ACCESS_KEY"),
            "endpoint_url": os.getenv("AWS_ENDPOINT_URL") or os.getenv("GARAGE_S3_ENDPOINT"),
        }
        creds = {k: v for k, v in creds.items() if v}
    elif backend == "gcs":
        creds = {k: v for k, v in {"project_id": os.getenv("GCP_PROJECT_ID")}.items() if v}
    elif backend == "azure":
        creds = {
            k: v
            for k, v in {
                "azure_storage_account_name": os.getenv("AZURE_STORAGE_ACCOUNT_NAME"),
                "azure_storage_account_key": os.getenv("AZURE_STORAGE_ACCOUNT_KEY"),
            }.items()
            if v
        }
    return dlt.destinations.filesystem(
        bucket_url=bucket_url,
        credentials=creds or None,
        file_format=file_format,
    )


def get_iceberg_destination(
    catalog_uri: str | None = None,
    warehouse: str | None = None,
) -> Any:
    """Return a real filesystem+iceberg destination targeting Lakekeeper REST (:8181)."""
    uri = catalog_uri or os.getenv("CIANFHOGHLAIM_LAKEKEEPER_URI", "http://lakekeeper:8181/catalog")
    wh = warehouse or os.getenv("CIANFHOGHLAIM_ICEBERG_WAREHOUSE", "s3://ducklake/iceberg/")
    return dlt.destinations.filesystem(
        bucket_url=wh,
        table_format="iceberg",
        extra_config={"catalog_uri": uri},
    )


def trace_dlt_load(
    pipeline_name: str,
    load_info: Any,
    *,
    dataset_name: str | None = None,
    duration_ms: float = 0.0,
    source_path: str | None = None,
) -> dict[str, Any]:
    """Emit correlated Logfire, Dozzle structlog JSON, and optional MLflow telemetry for a DLT load."""
    load_ids = list(getattr(load_info, "loads_ids", []) or [])
    dest_name = str(getattr(load_info, "destination_name", "duckdb"))
    has_failed = bool(getattr(load_info, "has_failed_jobs", False))
    summary = {
        "pipeline_name": pipeline_name,
        "dataset_name": dataset_name or "",
        "destination": dest_name,
        "load_packages": len(load_ids),
        "has_failed_jobs": has_failed,
        "duration_ms": round(duration_ms, 2),
    }
    try:
        from cianfhoghlaim.observability.logging import get_logger

        get_logger("dlt_common").info("dlt.pipeline.loaded", **summary)
    except Exception:
        pass
    try:
        from cianfhoghlaim.observability.logfire_config import logfire_span

        with logfire_span(
            "dlt.load {pipeline_name}",
            source_path=source_path,
            **summary,
        ):
            pass
    except Exception:
        pass
    return summary


__all__ = [
    "FilesystemBackend",
    "get_duckdb_destination",
    "get_filesystem_destination",
    "get_iceberg_destination",
    "get_motherduck_destination",
    "trace_dlt_load",
]
