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
    trace_dlt_load,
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
from .vertical_convergence import (
    CENTRAL_PUBLIC_DUCKDB,
    CIAN_VERTICAL_REGISTRY,
    DEFAULT_FROZEN_PARQUET_DIR,
    FORBIDDEN_ZONE_B_MARKERS,
    CianVerticalSpec,
    assert_zone_a_path_safe,
    connect_central_lakehouse,
    export_all_frozen_ducklake_parquets,
    get_ciandlithe_blig_matrix_rows,
)
from .hot_swap_router import (
    CANONICAL_DUCKLAKE_SCHEMAS,
    CANONICAL_VECTOR_TABLES,
    EMBEDDING_DIMENSION_CANONICAL,
    EMBEDDING_MODEL_CANONICAL,
    HotSwapLakehouseRouter,
    LakehouseEndpointSpec,
    assert_zone_a_uri_safe,
)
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
    "CANONICAL_DUCKLAKE_SCHEMAS",
    "CANONICAL_VECTOR_TABLES",
    "DEFAULT_DUCKLAKE_DSN",
    "DEFAULT_LANCE_REST_URI",
    "DEFAULT_LANCE_URI",
    "DEFAULT_LOCAL_LAKE_PATH",
    "EMBEDDING_DIMENSION_CANONICAL",
    "EMBEDDING_MODEL_CANONICAL",
    "MULTI_NATION_SYLLABUS_MANIFEST",
    "REPO_ROOT",
    "SCHOOL_SAFEGUARDING_POLICIES",
    "STANDARD_BI_SCHEMA_CONTRACT",
    "UNIFIED_MANIFEST_PARQUET",
    "CENTRAL_PUBLIC_DUCKDB",
    "CIAN_VERTICAL_REGISTRY",
    "DEFAULT_FROZEN_PARQUET_DIR",
    "FORBIDDEN_ZONE_B_MARKERS",
    "CianVerticalSpec",
    "FilesystemBackend",
    "HotSwapLakehouseRouter",
    "LakehouseEndpointSpec",
    "SafeguardingPolicySpec",
    "SubnationSpec",
    "assert_zone_a_path_safe",
    "assert_zone_a_uri_safe",
    "attach_ducklake",
    "attach_lance_namespace",
    "build_http_client",
    "compute_sha256",
    "configure_garage_s3_secret",
    "connect_central_lakehouse",
    "connect_lance_namespace",
    "deterministic_url_sha256",
    "enrich_ducklake_dsn",
    "export_all_frozen_ducklake_parquets",
    "extract_pdf_page_metadata",
    "get_ciandlithe_blig_matrix_rows",
    "get_duckdb_destination",
    "get_filesystem_destination",
    "get_iceberg_destination",
    "get_motherduck_destination",
    "lakehouse_connection",
    "local_ingest_cache_dir",
    "open_lance_store",
    "read_manifest_rows",
    "resolve_postgres_password",
    "trace_dlt_load",
    "use_local_scrapes",
]
