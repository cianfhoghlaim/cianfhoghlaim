"""Canonical dlt 1.33+ DuckLake, DuckDB-Lance, Parquet manifest, official corpus, and HTTP substrate."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .destinations import (
    FilesystemBackend,
    get_duckdb_destination,
    get_filesystem_destination,
    get_iceberg_destination,
    get_motherduck_destination,
)
from .duckdb_lance import (
    DEFAULT_DUCKLAKE_DSN,
    DEFAULT_LANCE_REST_URI,
    DEFAULT_LANCE_URI,
    DEFAULT_LOCAL_LAKE_PATH,
    attach_ducklake,
    attach_lance_namespace,
    configure_garage_s3_secret,
    connect_lance_namespace,
    enrich_ducklake_dsn,
    lakehouse_connection,
    open_lance_store,
    resolve_postgres_password,
)
from .http_factory import build_http_client, local_ingest_cache_dir, use_local_scrapes
from .official_corpus import (
    BRITISH_ISLES_SUBNATIONS,
    MULTI_NATION_SYLLABUS_MANIFEST,
    SCHOOL_SAFEGUARDING_POLICIES,
    SafeguardingPolicySpec,
    SubnationSpec,
    compute_sha256,
    deterministic_url_sha256,
    extract_pdf_page_metadata,
)

STANDARD_BI_SCHEMA_CONTRACT: dict[str, str] = {
    "tables": "evolve",
    "columns": "evolve",
    "data_type": "freeze",
}

REPO_ROOT = Path(__file__).resolve().parents[5]
UNIFIED_MANIFEST_PARQUET = REPO_ROOT / "stedding" / "ingest_queue" / "unified_manifest.parquet"


def read_manifest_rows(
    subnation_slug: str | None = None,
    education_phase: str | None = None,
    language: str | None = None,
) -> list[dict[str, Any]]:
    if not UNIFIED_MANIFEST_PARQUET.exists():
        return []
    import polars as pl

    lf = pl.scan_parquet(UNIFIED_MANIFEST_PARQUET)
    if subnation_slug:
        lf = lf.filter(pl.col("subnation_slug") == subnation_slug)
    if education_phase:
        lf = lf.filter(pl.col("education_phase") == education_phase)
    if language:
        lf = lf.filter(pl.col("language") == language)
    return lf.collect().to_dicts()


__all__ = [
    "BRITISH_ISLES_SUBNATIONS",
    "DEFAULT_DUCKLAKE_DSN",
    "DEFAULT_LANCE_REST_URI",
    "DEFAULT_LANCE_URI",
    "DEFAULT_LOCAL_LAKE_PATH",
    "MULTI_NATION_SYLLABUS_MANIFEST",
    "REPO_ROOT",
    "SCHOOL_SAFEGUARDING_POLICIES",
    "STANDARD_BI_SCHEMA_CONTRACT",
    "UNIFIED_MANIFEST_PARQUET",
    "FilesystemBackend",
    "SafeguardingPolicySpec",
    "SubnationSpec",
    "attach_ducklake",
    "attach_lance_namespace",
    "build_http_client",
    "compute_sha256",
    "configure_garage_s3_secret",
    "connect_lance_namespace",
    "deterministic_url_sha256",
    "enrich_ducklake_dsn",
    "extract_pdf_page_metadata",
    "get_duckdb_destination",
    "get_filesystem_destination",
    "get_iceberg_destination",
    "get_motherduck_destination",
    "lakehouse_connection",
    "local_ingest_cache_dir",
    "open_lance_store",
    "read_manifest_rows",
    "resolve_postgres_password",
    "use_local_scrapes",
]
