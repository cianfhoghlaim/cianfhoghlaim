"""ciancheiltis.dlt_sources.common — Tier-1-clean common helpers for Ciancheiltis DLT sources.

Routes exclusively through Tier-1 `cianfhoghlaim.dlt_common` and in-tree
`._http_factories` / `._duckdb_helpers` without importing non-Tier-1
`cianfhoghlaim.dlt_sources.*`.
"""
from __future__ import annotations

import os
from types import SimpleNamespace
from typing import Any

from . import _duckdb_helpers, _http_factories
from ._duckdb_helpers import (
    DEFAULT_DUCKLAKE_PATH,
    bulk_insert,
    create_language_namespace,
    get_duckdb_connection,
    verify_table_exists,
)
from ._http_factories import (
    HttpClientFactory,
    ainm_client,
    canuint_client,
    doras_client,
    duchas_client,
    logainm_client,
    tearma_client,
)

try:
    from cianfhoghlaim.dlt_common import (
        STANDARD_BI_SCHEMA_CONTRACT,
        build_http_client,
        get_duckdb_destination,
        get_filesystem_destination,
        get_iceberg_destination,
        get_motherduck_destination,
        local_ingest_cache_dir,
        use_local_scrapes,
    )
except ImportError:  # pragma: no cover - standalone fallback
    STANDARD_BI_SCHEMA_CONTRACT = {
        "tables": "evolve",
        "columns": "evolve",
        "data_type": "freeze",
    }
    build_http_client = None  # type: ignore[assignment]
    get_duckdb_destination = None  # type: ignore[assignment]
    get_filesystem_destination = None  # type: ignore[assignment]
    get_iceberg_destination = None  # type: ignore[assignment]
    get_motherduck_destination = None  # type: ignore[assignment]
    local_ingest_cache_dir = None  # type: ignore[assignment]

    def use_local_scrapes() -> bool:
        return os.environ.get("USE_LOCAL_SCRAPES", "").strip().lower() in {"1", "true", "yes"}


# Backwards-compatible namespace aliases backed strictly by Tier-1 `dlt_common` + local factories
http_client = _http_factories
destinations_cianfhoghlaim = SimpleNamespace(
    DEFAULT_DUCKLAKE_PATH=DEFAULT_DUCKLAKE_PATH,
    STANDARD_BI_SCHEMA_CONTRACT=STANDARD_BI_SCHEMA_CONTRACT,
    get_duckdb_connection=get_duckdb_connection,
    get_duckdb_destination=get_duckdb_destination,
    get_filesystem_destination=get_filesystem_destination,
    get_iceberg_destination=get_iceberg_destination,
    get_motherduck_destination=get_motherduck_destination,
)


def _recover_endpoint(url: str, fallback_rows: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Offline-safe endpoint fallback helper."""
    return list(fallback_rows or [])


endpoint_recovery = SimpleNamespace(
    use_local_scrapes=use_local_scrapes,
    recover_endpoint=_recover_endpoint,
)

firecrawl_source = SimpleNamespace(
    is_configured=lambda: bool(os.environ.get("FIRECRAWL_API_KEY")),
)

__all__ = [
    "DEFAULT_DUCKLAKE_PATH",
    "HttpClientFactory",
    "STANDARD_BI_SCHEMA_CONTRACT",
    "_duckdb_helpers",
    "_http_factories",
    "ainm_client",
    "build_http_client",
    "bulk_insert",
    "canuint_client",
    "create_language_namespace",
    "destinations_cianfhoghlaim",
    "doras_client",
    "duchas_client",
    "endpoint_recovery",
    "firecrawl_source",
    "get_duckdb_connection",
    "get_duckdb_destination",
    "get_filesystem_destination",
    "get_iceberg_destination",
    "get_motherduck_destination",
    "http_client",
    "local_ingest_cache_dir",
    "logainm_client",
    "tearma_client",
    "use_local_scrapes",
    "verify_table_exists",
]
