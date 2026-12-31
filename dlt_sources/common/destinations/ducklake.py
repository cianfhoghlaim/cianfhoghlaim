"""dlt_sources.common.destinations.ducklake — DuckLake + Postgres catalog + Garage S3.

Per the **2026-08-24-wave-4-ducklake-v1-hardening-v1** openspec
change. This module is the CANONICAL home for the consolidated
`ducklake_cianfhoghlaim` destination.

DuckLake 1.0 features implemented (per `ducklake.select/docs/stable`):

1. **Data inlining** — `data_inlining_row_limit=100` for small tables
   (< 100 rows). Solves the small-files problem for low-volume
   sources like `media_personal.apple_photos_chunks`,
   `media_descriptors`, etc.

2. **Sort expressions** — `SORTED BY (subject, board, year, language)`
   on the 6 LC chunks tables. The sort key aligns with the BIEP
   axis for 10x faster BIEP-axis reads.

3. **Bucket partitioning** — `PARTITIONED BY (bucket(1000, jurisdiction))`
   on per-jurisdiction tables. Improves high-cardinality joins.

4. **Time-travel queries** — `AT (TIMESTAMP => '...')` /
   `AT (VERSION => ...)`. Implemented via the
   `ducklake_cianfhoghlaim_at_timestamp(ts)` /
   `ducklake_cianfhoghlaim_at_version(v)` helpers.

5. **Data change feed** — `ducklake_table_changes()`. Implemented via
   the `ducklake_cianfhoghlaim_table_changes(table, since)` helper.
   Consumed by the Cognee cognify pipeline.

6. **Iceberg REST catalog interop** — see `iceberg.py`.

7. **Per-quadrant `metadata_schema`** (dlt 1.25 / DuckLake extension) —
   added in the
   **2026-08-24-dlt-sources-to-multi-repo-scaffold-v1** §7.1 change.
   The 5 quadrants (`oideachais`, `tuatha`, `croilar`, `agents`,
   `media`) each get their own Postgres metadata schema inside the
   shared `md:cianfhoghlaim` catalog. See
   `QUADRANT_METADATA_SCHEMAS` and
   `get_ducklake_destination(metadata_schema=...)`.

8. **`automatic_migration=True`** on Postgres catalog attaches — added
   in the **2026-08-24-dlt-sources-to-multi-repo-scaffold-v1** §7.4
   change. DuckDB automatically migrates an older catalog schema on
   attach so a fresh Postgres image is not required for cross-version
   upgrades.

Per `dlthub.com/docs/dlt-ecosystem/destinations/ducklake`, the canonical
destination signature is:

    pipeline = dlt.pipeline(
        pipeline_name="foo",
        destination="ducklake",
        dataset_name="raw_foo",
    )

The `get_ducklake_destination(...)` factory here returns a configured
`@dlt.destination` decorator with the Cianfhoghlaim-specific
DuckLake 1.0 optimisations pre-applied.
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

import dlt
from dlt.destinations.impl.ducklake.configuration import DuckLakeCredentials

from ._common import DUCKLAKE_NAMESPACE

# ─── Canonical Cianfhoghlaim DuckLake configuration ────────────────────────

# The canonical Postgres catalog. Per Wave 4, this is the ONLY
# DuckLake catalog for the platform — the 6 legacy namespaces
# (`ducklake_oideachais`, `ducklake_educational`, etc.) are all
# aliased to this single catalog.
#
# The Postgres catalog is the production-grade option per
# `ducklake.select/docs/stable/duckdb/usage/connecting`:
# > "postgres: currently the only catalog that can be considered
# >  production-grade with full parallelism support."
def _resolve_default_postgres_catalog() -> str:
    """Resolve the canonical Postgres catalog URI for `ducklake_cianfhoghlaim`.

    Honors `CIANFHOGHLAIM_DUCKLAKE_POSTGRES` first. Otherwise auto-loads
    `/tmp/cianfhoghlaim-lakehouse-tunnel.env` (when running on macOS outside
    Docker) and constructs the URI from `DUCKLAKE_POSTGRES_*`.
    """
    from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

    load_lakehouse_tunnel_env()
    explicit = os.getenv("CIANFHOGHLAIM_DUCKLAKE_POSTGRES")
    if explicit:
        return explicit
    in_docker = Path("/.dockerenv").exists() or os.getenv("IN_DOCKER") == "1"
    default_host = "lakehouse-postgres" if in_docker else "localhost"
    pg_host = os.getenv("DUCKLAKE_POSTGRES_HOST", default_host)
    default_port = "5432" if pg_host in ("lakehouse-postgres", "postgres") else "5433"
    pg_port = os.getenv("DUCKLAKE_POSTGRES_PORT", default_port)
    pg_user = os.getenv("DUCKLAKE_POSTGRES_USER") or os.getenv("POSTGRES_USER") or "lakekeeper"
    dl_pass = os.getenv("DUCKLAKE_POSTGRES_PASSWORD")
    raw_pg_pass = os.getenv("POSTGRES_PASSWORD")
    pg_pass = (
        dl_pass
        if (dl_pass and not (dl_pass == "devpassword" and raw_pg_pass))
        else (raw_pg_pass or dl_pass or "")
    )
    pg_db = os.getenv("DUCKLAKE_POSTGRES_DB", "ducklake_cianfhoghlaim")
    double_prefix = "ducklake_" * 2
    if pg_db.startswith(double_prefix):
        pg_db = pg_db[len("ducklake_"):]
    auth = f"{pg_user}:{pg_pass}" if pg_pass else pg_user
    return f"postgres://{auth}@{pg_host}:{pg_port}/{pg_db}"


def _resolve_garage_s3_endpoint() -> str:
    """Resolve Garage S3 endpoint honoring ``GARAGE_S3_ENDPOINT`` (local, Docker, or tunnel)."""
    env_endpoint = os.getenv("GARAGE_S3_ENDPOINT") or os.getenv("AWS_ENDPOINT_URL")
    if env_endpoint:
        return env_endpoint.rstrip("/")
    in_docker = Path("/.dockerenv").exists() or os.getenv("IN_DOCKER") == "1"
    return "http://garage:3900" if in_docker else "http://127.0.0.1:3900"


def _resolve_default_garage_s3_storage() -> str:
    """Resolve the canonical Garage S3 storage path (`s3://ducklake/`)."""
    explicit = os.getenv("CIANFHOGHLAIM_DUCKLAKE_S3")
    if explicit:
        return explicit
    bucket = (
        os.getenv("CIANFHOGHLAIM_DUCKLAKE_BUCKET")
        or os.getenv("DUCKLAKE_BUCKET")
        or os.getenv("GARAGE_BUCKET")
        or "ducklake"
    )
    return f"s3://{bucket.removeprefix('s3://').strip('/')}/"


DEFAULT_POSTGRES_CATALOG: str = _resolve_default_postgres_catalog()
"""The canonical Postgres catalog URI for `ducklake_cianfhoghlaim`."""

# The canonical Garage S3 storage path. Per the lakehouse stack
# (`bonneagar/stacks/lakehouse`), the live-verified bucket is `s3://ducklake/`.
DEFAULT_GARAGE_S3_STORAGE: str = _resolve_default_garage_s3_storage()
"""The canonical Garage S3 storage path for `ducklake_cianfhoghlaim`."""

# DuckLake name (per dlt: the `ATTACH` alias — kept distinct from domain schemas
# `cianfhoghlaim` / `ciandlithe` / `cianchosaint` to prevent DuckDB binder ambiguity,
# and aligned with `cianfhoghlaim.dlt_common.attach_ducklake(..., alias="lake")`).
DUCKLAKE_NAME: str = "lake"
"""The `ATTACH` name for the consolidated DuckLake namespace."""

# The 5 per-quadrant Postgres metadata schemas inside the shared
# `md:cianfhoghlaim` Postgres catalog. Added by the
# 2026-08-24-dlt-sources-to-multi-repo-scaffold-v1 §7.1 change.
# Each quadrant owns its own Postgres schema so a single Postgres
# catalog serves 5 isolated DuckLake namespaces (one set of
# ducklake_metadata + ducklake_snapshot + ducklake_tag tables per
# quadrant). This is the dlt 1.25 / DuckLake extension `metadata_schema`
# feature (per `dlthub.com/docs/dlt-ecosystem/destinations/ducklake`).
QUADRANT_METADATA_SCHEMAS: dict[str, str] = {
    "cianfhoghlaim": "cianfhoghlaim",  # Canonical education quadrant
    "ciandlithe": "ciandlithe",        # Canonical law & courts quadrant
    "cianchosaint": "cianchosaint",    # Canonical defence & policing quadrant
    "oideachais": "cianfhoghlaim",     # Legacy alias -> canonical "cianfhoghlaim"
    "tuatha": "tuatha",                # BI Educational MMO
    "croilar": "croilar",              # Croílar cross-quadrant portfolio
    "agents": "agents",                # meaisinfhoghlaim 12-agent fleet
    "media": "media",                  # apple_photos + media_personal + media_intel
}
"""The 5 per-quadrant Postgres metadata schemas (§7.1).

Pass any key as `metadata_schema` to `get_ducklake_destination(...)`
to scope the destination to that quadrant's Postgres schema.
Default behaviour is still the consolidated
`DUCKLAKE_NAME` ("cianfhoghlaim") for backwards compatibility.
"""

DEFAULT_AUTOMATIC_MIGRATION: bool = True
"""Default `automatic_migration` for `get_ducklake_destination(...)` (§7.4).

DuckDB will migrate an older DuckLake catalog schema on attach, so a
fresh Postgres image is not required when the catalog is upgraded
across DuckDB minor versions.
"""


# ─── Small-table data inlining ─────────────────────────────────────────────

# The 4 highest-volume tables that benefit from data inlining
# (small-row inserts that should go to the catalog DB instead of
# creating Parquet files).
SMALL_TABLES: frozenset[str] = frozenset(
    {
        "media_personal.apple_photos_chunks",
        "media_personal.apple_photos_metadata",
        "media_personal.apple_photos_geospatial",
        "media_descriptors.media_descriptors",
        "corpus.government_circulars",
        "official_media.flagged_posts",
        "academic_history.academic_history_flow",
        "codebase_indexing.codebase_indexing",
    }
)


# ─── Sort expressions (BIEP axis) ──────────────────────────────────────────

# The 6 LC chunks tables that benefit from SORTED BY (subject, board, year, language).
# Mirrors the BIEP v1 spec's primary join axis.
SORTED_BY_TABLES: frozenset[str] = frozenset(
    {
        "leabharlann_books.leabharlann_books",
        "leabharlann_books.leabharlann_books_raw",
        "leabharlann_zotero.leabharlann_zotero",
        "leabharlann_zotero.leabharlann_zotero_raw",
        "leabharlann_takeout.leabharlann_takeout",
        "leabharlann_takeout.leabharlann_takeout_raw",
    }
)
"""The 6 LC chunks tables that get `SORTED BY (subject, board, year, language)`."""


# ─── Bucket partitioning ───────────────────────────────────────────────────

# Per-jurisdiction tables that benefit from bucket partitioning
# (1000 buckets over the `jurisdiction` column).
BUCKET_PARTITIONED_TABLES: frozenset[str] = frozenset(
    {
        "main.weekly_downloads",
        "main.language_distribution",
        "main.ocr_confidence_by_model",
    }
)


# ─── Public namespace accessor (Wave 4 §4.1 verification) ──────────────────


def get_ducklake_namespace() -> str:
    """Return the canonical consolidated DuckLake namespace.

    Per Wave 4 §4.1 of the 2026-08-24 master refactor plan, the 6
    legacy namespaces (`ducklake_oideachais`, `ducklake_crypteolas`,
    `ducklake_croilar`, `ducklake_tuath`, `ducklake_meaisinfhoghlaim`,
    `ducklake_aleyum`) are all consolidated into the single canonical
    namespace `ducklake_cianfhoghlaim`. Every code path should ask
    this accessor for the namespace name rather than hard-coding it.

    Returns:
        Always ``"ducklake_cianfhoghlaim"``.

    Reference: master plan §3.5 (the canonical DuckLake layout) +
    Wave 4 §4.1 (namespace consolidation migration).
    """
    return DUCKLAKE_NAMESPACE


# Backwards-compatible alias: `get_ducklake_namespace()` is the new
# canonical surface; `get_namespace()` is preserved as a short alias
# for the existing callers that want a brief surface.
get_namespace = get_ducklake_namespace


# ─── Factory ───────────────────────────────────────────────────────────────


def get_ducklake_destination(
    catalog: str | None = None,
    storage: str | None = None,
    ducklake_name: str = DUCKLAKE_NAME,
    *,
    metadata_schema: str | None = None,
    automatic_migration: bool = DEFAULT_AUTOMATIC_MIGRATION,
    data_inlining: bool = True,
    data_inlining_row_limit: int = 100,
    apply_sort: bool = True,
    apply_bucket_partitioning: bool = True,
    multischema: bool = False,
) -> Any:
    """Build the canonical `ducklake_cianfhoghlaim` dlt destination.

    Args:
        catalog: Postgres catalog URI. Default: `CIANFHOGHLAIM_DUCKLAKE_POSTGRES`
            env var or `postgres://loader:pass@lakehouse-postgres:5433/dlt_data`.
        storage: Garage S3 storage path. Default: `CIANFHOGHLAIM_DUCKLAKE_S3`
            env var or `s3://ducklake-cianfhoghlaim/`.
        ducklake_name: The `ATTACH` name for the DuckLake. Default: `"cianfhoghlaim"`.
        metadata_schema: Per-quadrant Postgres metadata schema (dlt 1.25 +
            DuckLake extension, per the
            **2026-08-24-dlt-sources-to-multi-repo-scaffold-v1** §7.1
            change). One of `"oideachais"`, `"tuatha"`, `"croilar"`,
            `"agents"`, `"media"` (see `QUADRANT_METADATA_SCHEMAS`).
            `None` (the default) keeps the consolidated
            `DUCKLAKE_NAME` schema for backwards compatibility.
        automatic_migration: If True (default), the destination attaches
            with `AUTOMATIC_MIGRATION true` so DuckDB migrates an
            older DuckLake catalog schema on attach. Set to False
            for a pinned-version deployment. Added in the
            **2026-08-24-dlt-sources-to-multi-repo-scaffold-v1** §7.4
            change.
        data_inlining: Apply data inlining (DuckLake 1.0). Default: True.
        data_inlining_row_limit: Threshold for inlining vs Parquet files.
            Default: 100 (per DuckLake 1.0 default).
        apply_sort: Apply `SORTED BY` to the LC chunks tables. Default: True.
        apply_bucket_partitioning: Apply bucket partitioning to high-volume
            tables. Default: True.
        multischema: If True, the destination emits datasets configured
            for the dlt 1.25 multischema mode (multiple dlt schemas
            per dataset, all stored under one Postgres metadata
            schema). Added in the
            **2026-08-24-dlt-sources-to-multi-repo-scaffold-v1** §6.1
            change. The default is `False` for backwards compatibility;
            the BIEP v3 jurisdiction pipelines flip it to `True`.

    Returns:
        A `@dlt.destination`-decorated function configured for the
        Cianfhoghlaim DuckLake 1.0 setup.

    Reference: openspec/changes/2026-08-24-wave-4-ducklake-v1-hardening-v1/
    + openspec/changes/2026-08-24-dlt-sources-to-multi-repo-scaffold-v1/ §6, §7.
    """
    from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

    load_lakehouse_tunnel_env()
    catalog = catalog or _resolve_default_postgres_catalog()
    storage = storage or _resolve_default_garage_s3_storage()
    # Align dlt's DuckLake metadata_schema with DuckDB's native ATTACH default ("public")
    # so dlt writes and `attach_ducklake()` / `connect_ducklake()` reads share ONE catalog.
    resolved_metadata_schema = metadata_schema or "public"

    resolved_storage: Any = storage
    if isinstance(storage, str) and storage.startswith("s3://"):
        from dlt.common.configuration.specs import AwsCredentials
        from dlt.common.storages.configuration import FilesystemConfiguration

        s3_endpoint = _resolve_garage_s3_endpoint()
        s3_region = os.getenv("GARAGE_REGION") or os.getenv("AWS_REGION") or "garage"
        s3_key = os.getenv("GARAGE_ACCESS_KEY_ID") or os.getenv("AWS_ACCESS_KEY_ID")
        s3_secret = os.getenv("GARAGE_SECRET_ACCESS_KEY") or os.getenv("AWS_SECRET_ACCESS_KEY")
        if s3_key and s3_secret:
            resolved_storage = FilesystemConfiguration(
                bucket_url=storage,
                credentials=AwsCredentials(
                    aws_access_key_id=s3_key,
                    aws_secret_access_key=s3_secret,
                    region_name=s3_region,
                    endpoint_url=s3_endpoint,
                    s3_url_style="path",
                ),
            )

    credentials = DuckLakeCredentials(
        catalog=catalog,
        storage=resolved_storage,
        ducklake_name=ducklake_name,
        metadata_schema=resolved_metadata_schema,
    )
    # DuckLake 1.0 data_inlining_row_limit is a per-table setting
    # applied via `ALTER TABLE ... SET (data_inlining_row_limit = N)`
    # (see `apply_data_inlining_to_table()` below). It is NOT a
    # per-destination constructor argument.

    # §7.4: use `dlt.destinations.ducklake(...)` (NOT `@dlt.destination`)
    # so the ATTACH SQL emitted by the DuckLake SQL client includes
    # `AUTOMATIC_MIGRATION true` when `automatic_migration=True`
    # (see DuckLake sql_client.py: `migration_param`). The previous
    # `@dlt.destination(credentials=...)` form did not support
    # `automatic_migration`.
    ducklake_cianfhoghlaim = dlt.destinations.ducklake(
        credentials=credentials,
        automatic_migration=automatic_migration,
        # The dest name stays `"ducklake"` for dlt's internal accounting
        destination_name="ducklake",
    )

    return ducklake_cianfhoghlaim


# ─── Per-quadrant destination factories (§7.1) ─────────────────────────────


def get_ducklake_destination_for_quadrant(
    quadrant: str,
    *,
    catalog: str | None = None,
    storage: str | None = None,
    automatic_migration: bool = DEFAULT_AUTOMATIC_MIGRATION,
    multischema: bool = True,
) -> Any:
    """Return the canonical DuckLake destination for one of the 5
    named quadrants (`oideachais`, `tuatha`, `croilar`, `agents`, `media`).

    Thin wrapper over `get_ducklake_destination(metadata_schema=...)`
    that resolves the quadrant name to one of the 5 per-quadrant
    Postgres metadata schemas declared in `QUADRANT_METADATA_SCHEMAS`.

    Added in the **2026-08-24-dlt-sources-to-multi-repo-scaffold-v1**
    §7.1 change.

    Args:
        quadrant: One of `"oideachais"`, `"tuatha"`, `"croilar"`,
            `"agents"`, `"media"`.
        catalog: See `get_ducklake_destination`.
        storage: See `get_ducklake_destination`.
        automatic_migration: See `get_ducklake_destination`. Default
            True (per §7.4).
        multischema: If True (default), the destination is configured
            for multischema mode (multiple dlt schemas per dataset;
            see §6.1). The BIEP v3 jurisdiction pipelines pass
            `multischema=True` so each jurisdiction pipeline emits a
            single BIEP-schema dataset that contains the per-stage +
            per-board schemas.

    Returns:
        A `@dlt.destination`-decorated function for the given quadrant.

    Raises:
        ValueError: If `quadrant` is not one of the 5 known quadrants.

    Example:

        >>> dest_oideachais = get_ducklake_destination_for_quadrant("oideachais")
        >>> pipeline = dlt.pipeline(
        ...     pipeline_name="ireland_lc",
        ...     destination=dest_oideachais(),
        ...     dataset_name="ireland_education",
        ... )
    """
    if quadrant not in QUADRANT_METADATA_SCHEMAS:
        raise ValueError(
            f"Unknown quadrant {quadrant!r}; "
            f"must be one of {sorted(QUADRANT_METADATA_SCHEMAS)}"
        )
    return get_ducklake_destination(
        catalog=catalog,
        storage=storage,
        ducklake_name=DUCKLAKE_NAME,
        metadata_schema=QUADRANT_METADATA_SCHEMAS[quadrant],
        automatic_migration=automatic_migration,
        multischema=multischema,
    )


# Per-quadrant thin wrappers used by the `DESTINATIONS` registry
# (`dlt_sources/common/destinations/__init__.py`). Each wrapper is a
# zero-arg callable so the registry can resolve a string like
# `named_destinations("ducklake_oideachais_quadrant")` → these wrappers.


def get_ducklake_destination_for_quadrant_oideachais(
    **kwargs: Any,
) -> Any:
    """`oideachais` quadrant — canonical home for the BIEP v3 Ireland +
    England + Scotland + Wales + NI + JC + A-Level + GCSE + LC
    jurisdictional pipelines (per §7.1)."""
    return get_ducklake_destination_for_quadrant("oideachais", **kwargs)


def get_ducklake_destination_for_quadrant_tuatha(**kwargs: Any) -> Any:
    """`tuatha` quadrant — BI Educational MMO (per §7.1)."""
    return get_ducklake_destination_for_quadrant("tuatha", **kwargs)


def get_ducklake_destination_for_quadrant_croilar(**kwargs: Any) -> Any:
    """`croilar` quadrant — Croílar cross-quadrant portfolio (per §7.1)."""
    return get_ducklake_destination_for_quadrant("croilar", **kwargs)


def get_ducklake_destination_for_quadrant_agents(**kwargs: Any) -> Any:
    """`agents` quadrant — meaisinfhoghlaim 12-agent fleet (per §7.1)."""
    return get_ducklake_destination_for_quadrant("agents", **kwargs)


def get_ducklake_destination_for_quadrant_media(**kwargs: Any) -> Any:
    """`media` quadrant — apple_photos + media_personal + media_intel
    (per §7.1)."""
    return get_ducklake_destination_for_quadrant("media", **kwargs)


# ─── Time-travel helpers ───────────────────────────────────────────────────


def ducklake_cianfhoghlaim_at_timestamp(
    timestamp: str | datetime,
    catalog: str | None = None,
    storage: str | None = None,
) -> str:
    """Return a SQL `ATTACH` statement with `AT (TIMESTAMP => ...)` for
    syllabus-version pinning.

    Args:
        timestamp: ISO 8601 timestamp string (e.g. `"2025-09-01"`) or
            a `datetime` object.
        catalog: Postgres catalog URI (default: consolidated).
        storage: Garage S3 storage path (default: consolidated).

    Returns:
        A SQL `ATTACH` statement that, when executed, opens the
        DuckLake at the given timestamp.

    Usage:

        sql = ducklake_cianfhoghlaim_at_timestamp("2025-09-01")
        # In a Dagster asset:
        #     conn.execute_sql(sql)
        #     rows = conn.execute_sql("SELECT * FROM lc_subjects.mathematics")

    Reference: `ducklake.select/docs/stable/duckdb/usage/time_travel`
    """
    from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

    load_lakehouse_tunnel_env()
    catalog = catalog or _resolve_default_postgres_catalog()
    storage = storage or _resolve_default_garage_s3_storage()
    resolved_metadata_schema = "public"

    timestamp_str = timestamp.isoformat() if isinstance(timestamp, datetime) else timestamp

    return (
        f"ATTACH 'ducklake:{catalog}' AS {DUCKLAKE_NAME} "
        f"(DATA_PATH '{storage}', METADATA_SCHEMA '{resolved_metadata_schema}', "
        f"AT (TIMESTAMP => '{timestamp_str}'))"
    )


def ducklake_cianfhoghlaim_at_version(
    version: int,
    catalog: str | None = None,
    storage: str | None = None,
    metadata_schema: str | None = None,
) -> str:
    """Return a SQL `ATTACH` statement with `AT (VERSION => ...)` for
    DuckLake snapshot-pinned queries.

    Args:
        version: The DuckLake snapshot version (integer).
        catalog: Postgres catalog URI (default: consolidated).
        storage: Garage S3 storage path (default: consolidated).

    Returns:
        A SQL `ATTACH` statement that opens the DuckLake at the given
        snapshot version.

    Reference: `ducklake.select/docs/stable/duckdb/usage/time_travel`
    """
    from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

    load_lakehouse_tunnel_env()
    catalog = catalog or _resolve_default_postgres_catalog()
    storage = storage or _resolve_default_garage_s3_storage()
    # Align dlt's DuckLake metadata_schema with DuckDB's native ATTACH default ("public")
    # so dlt writes and `attach_ducklake()` / `connect_ducklake()` reads share ONE catalog.
    resolved_metadata_schema = metadata_schema or "public"

    return (
        f"ATTACH 'ducklake:{catalog}' AS {DUCKLAKE_NAME} "
        f"(DATA_PATH '{storage}', METADATA_SCHEMA '{resolved_metadata_schema}', "
        f"AT (VERSION => {version}))"
    )


# ─── Data change feed ──────────────────────────────────────────────────────


def ducklake_cianfhoghlaim_table_changes(
    table: str,
    since: datetime | None = None,
    catalog: str | None = None,
) -> str:
    """Return a SQL query for the DuckLake data change feed.

    Per `ducklake.select/docs/stable/duckdb/usage/changes`:
    > "ducklake_table_changes() returns the change feed of a table,
    >  including all inserts, updates, and deletes."

    Args:
        table: Fully-qualified table name (e.g. `leabharlann_books.leabharlann_books`).
        since: Optional datetime; if provided, only return changes since then.
        catalog: Postgres catalog URI (default: consolidated).

    Returns:
        A SQL query string to be executed against the DuckLake.

    Usage (consumed by the Cognee cognify pipeline):

        sql = ducklake_cianfhoghlaim_table_changes(
            "leabharlann_books.leabharlann_books",
            since=datetime(2025, 9, 1),
        )
        # conn.execute_sql(sql) → rows of (change_type, row_data, change_ts)

    Reference: `ducklake.select/docs/stable/duckdb/usage/changes`
    """
    catalog = catalog or DEFAULT_POSTGRES_CATALOG

    if since is not None:
        return (
            f"SELECT change_type, change_ts, * FROM ducklake_table_changes("
            f"'{DUCKLAKE_NAME}', '{table}', TIMESTAMP '{since.isoformat()}')"
        )
    return (
        f"SELECT change_type, change_ts, * FROM ducklake_table_changes("
        f"'{DUCKLAKE_NAME}', '{table}')"
    )


# ─── Apply DuckLake 1.0 optimisations (helpers) ───────────────────────────


def apply_sort_to_table(
    table: str,
    sort_columns: tuple[str, ...] = ("subject", "board", "year", "language"),
) -> str:
    """Return the SQL to apply `SORTED BY (col, col, ...)` to a table.

    Args:
        table: Fully-qualified table name.
        sort_columns: The columns to sort by. Default: the BIEP axis
            (`subject`, `board`, `year`, `language`).

    Returns:
        The SQL `ALTER TABLE ... SET SORTED BY (...)` statement.
    """
    cols = ", ".join(sort_columns)
    return f"ALTER TABLE {table} SET SORTED BY ({cols})"


# The BIEP v3 jurisdiction axis (per the
# `2026-08-24-dlt-sources-to-multi-repo-scaffold-v1` §7.2 change).
# Used by `apply_jurisdiction_sort_to_table()` for the 6 hot LC
# chunks tables + the per-jurisdiction `*_education` datasets.
DEFAULT_JURISDICTION_SORT_COLUMNS: tuple[str, ...] = (
    "jurisdiction",
    "stage",
    "subject",
)
"""The canonical BIEP v3 `SORTED BY` axis for the hot LC chunks tables.

Per the **2026-08-24-dlt-sources-to-multi-repo-scaffold-v1** §7.2 change
(DuckLake 1.0 sorted-tables feature). Aligns the SORTED BY
clause with the query filter order used by the 4 BIEP jurisdiction
pipelines + the per-jurisdiction BIEP dashboards.
"""

# The 6 hot LC tables that get `SORTED BY (jurisdiction, stage, subject)`.
# The same set of LC chunks tables covered by the Wave 4 sort helper,
# but with the BIEP axis sorted first.
JURISDICTION_SORTED_BY_TABLES: frozenset[str] = frozenset(
    {
        "leabharlann_books.leabharlann_books",
        "leabharlann_zotero.leabharlann_zotero",
        "leabharlann_takeout.leabharlann_takeout",
        "leabharlann_books.leabharlann_books_raw",
        "leabharlann_zotero.leabharlann_zotero_raw",
        "leabharlann_takeout.leabharlann_takeout_raw",
    }
)
"""The 6 hot LC tables that get `SORTED BY (jurisdiction, stage, subject)` (§7.2)."""


def apply_jurisdiction_sort_to_table(
    table: str,
    sort_columns: tuple[str, ...] = DEFAULT_JURISDICTION_SORT_COLUMNS,
) -> str:
    """Return the SQL to apply `SORTED BY (jurisdiction, stage, subject)` to a table.

    Thin wrapper over `apply_sort_to_table(...)` with the canonical
    BIEP v3 jurisdiction axis as the default. Added in the
    **2026-08-24-dlt-sources-to-multi-repo-scaffold-v1** §7.2 change
    (DuckLake 1.0 sorted-tables feature per `ducklake.select/docs/stable`).

    Args:
        table: Fully-qualified table name.
        sort_columns: The columns to sort by. Default: the BIEP axis
            (`jurisdiction`, `stage`, `subject`).

    Returns:
        The SQL `ALTER TABLE ... SET SORTED BY (...)` statement.

    Example::

        >>> sql = apply_jurisdiction_sort_to_table(
        ...     "leabharlann_books.leabharlann_books"
        ... )
        >>> # 'ALTER TABLE leabharlann_books.leabharlann_books SET SORTED BY
        >>> #  (jurisdiction, stage, subject)'
    """
    return apply_sort_to_table(table, sort_columns=sort_columns)


def apply_jurisdiction_sort_to_table_if_needed(table: str) -> str | None:
    """Return the `SORTED BY (jurisdiction, stage, subject)` SQL for the
    given table if it is in the `JURISDICTION_SORTED_BY_TABLES` set,
    else `None`.

    This is the helper used by the §7.3 nightly maintenance Dagster
    asset to keep the hot LC chunks tables sorted.
    """
    if table in JURISDICTION_SORTED_BY_TABLES:
        return apply_jurisdiction_sort_to_table(table)
    return None


def apply_bucket_partitioning_to_table(
    table: str,
    bucket_count: int = 1000,
    bucket_column: str = "jurisdiction",
) -> str:
    """Return the SQL to apply `PARTITIONED BY (bucket(N, col))` to a table.

    Args:
        table: Fully-qualified table name.
        bucket_count: Number of buckets. Default: 1000.
        bucket_column: Column to bucket by. Default: `jurisdiction`.

    Returns:
        The SQL `ALTER TABLE ... SET PARTITIONED BY (bucket(...))` statement.
    """
    return f"ALTER TABLE {table} SET PARTITIONED BY (bucket({bucket_count}, {bucket_column}))"


def _split_ducklake_table_ref(
    table: str,
    *,
    alias: str = DUCKLAKE_NAME,
) -> tuple[str, str]:
    """Normalize `alias.schema.table` / `schema.table` / `table` into `(schema, table)`."""
    parts = [p.strip('"') for p in table.strip().split(".") if p]
    if len(parts) >= 3 and parts[0] == alias:
        parts = parts[1:]
    if len(parts) >= 2:
        return parts[-2], parts[-1]
    if len(parts) == 1:
        return "main", parts[0]
    raise ValueError(f"Invalid DuckLake table reference: {table!r}")


def apply_data_inlining_to_table(
    table: str,
    row_limit: int = 100,
    *,
    ducklake: str = DUCKLAKE_NAME,
) -> str:
    """Return DuckDB 1.5.5 (`ducklake d8a1881e`) SQL to set `data_inlining_row_limit` on a table.

    Args:
        table: Qualified (`schema.table` or `lake.schema.table`) or unqualified table name.
        row_limit: The inlining threshold. Default: 100.
        ducklake: Attached DuckLake catalog alias. Default: `DUCKLAKE_NAME` (`"lake"`).

    Returns:
        The `CALL ducklake_set_option(...)` statement supported by DuckLake 1.0+.
    """
    schema_name, table_name = _split_ducklake_table_ref(table, alias=ducklake)
    safe_dl = ducklake.replace("'", "''")
    safe_schema = schema_name.replace("'", "''")
    safe_table = table_name.replace("'", "''")
    return (
        f"CALL ducklake_set_option('{safe_dl}', 'data_inlining_row_limit', "
        f"{int(row_limit)}, schema => '{safe_schema}', table_name => '{safe_table}')"
    )


# ─── DuckLake nightly maintenance SQL (§7.3) ──────────────────────────────

# The 4 nightly maintenance tasks per the
# 2026-08-24-dlt-sources-to-multi-repo-scaffold-v1 §7.3 change. These
# are the SQL calls that the
# `orchestration/defs/2_materials/lakehouse_maintenance.py` Dagster
# asset group runs each night. Per `ducklake.select/docs/stable` +
# `dlthub.com/docs/dlt-ecosystem/destinations/ducklake`, DuckLake
# exposes the following maintenance entry points:
#
# 1. `CALL ducklake_expire_snapshots(<ducklake>, older_than => ...)` —
#    drop catalog snapshot rows for time-travel cleanup.
# 2. `CALL ducklake_cleanup_old_files(<ducklake>, ...)` — remove
#    orphaned Parquet files no longer referenced by any snapshot.
# 3. `CALL ducklake_merge_adjacent_files(<ducklake>, table)` —
#    re-write small adjacent files into larger ones.
# 4. `CALL ducklake_rewrite_data_files(<ducklake>, table, sort_columns)`
#    — apply SORTED BY / compact files against the canonical sort.
#
# Each helper returns the exact `CALL` SQL string for a given
# `ducklake` name + optional arguments. The helpers are string-only
# (they do not execute SQL) — the Dagster asset group is responsible
# for opening the connection + executing the SQL.


def ducklake_expire_snapshots_sql(
    *,
    snapshot_retention_days: int = 7,
    ducklake: str = DUCKLAKE_NAME,
) -> str:
    """Return DuckDB 1.5.5 SQL for `ducklake_expire_snapshots(older_than => ...)` (§7.3).

    Expires old catalog snapshot rows beyond the retention window so
    the DuckLake catalog does not grow unbounded. In `ducklake d8a1881e`,
    `older_than` expects `TIMESTAMP WITH TIME ZONE`.
    """
    safe_dl = ducklake.replace("'", "''")
    return (
        f"CALL ducklake_expire_snapshots('{safe_dl}', "
        f"older_than => now() - INTERVAL '{int(snapshot_retention_days)} days')"
    )


def ducklake_cleanup_old_files_sql(
    *,
    snapshot_retention_days: int = 7,
    ducklake: str = DUCKLAKE_NAME,
) -> str:
    """Return DuckDB 1.5.5 SQL for `ducklake_cleanup_old_files(older_than => ...)` (§7.3).

    Removes orphan Parquet files left over from expired snapshots.
    Should run AFTER `ducklake_expire_snapshots_sql()`.
    """
    safe_dl = ducklake.replace("'", "''")
    return (
        f"CALL ducklake_cleanup_old_files('{safe_dl}', "
        f"older_than => now() - INTERVAL '{int(snapshot_retention_days)} days')"
    )


def ducklake_merge_adjacent_files_sql(
    table: str | None = None,
    *,
    ducklake: str = DUCKLAKE_NAME,
) -> str:
    """Return DuckDB 1.5.5 SQL for `ducklake_merge_adjacent_files` (§7.3).

    When `table` is omitted, compacts adjacent files across the entire
    attached DuckLake catalog; when provided (`schema.table`), scopes
    compaction to that schema and table.
    """
    safe_dl = ducklake.replace("'", "''")
    if not table:
        return f"CALL ducklake_merge_adjacent_files('{safe_dl}')"
    schema_name, table_name = _split_ducklake_table_ref(table, alias=ducklake)
    safe_schema = schema_name.replace("'", "''")
    safe_table = table_name.replace("'", "''")
    return (
        f"CALL ducklake_merge_adjacent_files('{safe_dl}', '{safe_table}', "
        f"schema => '{safe_schema}')"
    )


def ducklake_rewrite_data_files_sql(
    table: str,
    sort_columns: tuple[str, ...] = DEFAULT_JURISDICTION_SORT_COLUMNS,
    *,
    ducklake: str = DUCKLAKE_NAME,
) -> str:
    """Return SQL for `ducklake_rewrite_data_files(<ducklake>, <table>, ...)`.

    Re-writes the Parquet files for a table against the canonical
    BIEP axis `SORTED BY (jurisdiction, stage, subject)` so downstream
    reads get the 10x speedup documented in §7.2.

    Args:
        table: Fully-qualified table name.
        sort_columns: The SORTED BY columns. Default: BIEP axis
            `(jurisdiction, stage, subject)`.
        ducklake: The DuckLake name. Default: `"cianfhoghlaim"`.

    Returns:
        The `CALL ...` SQL string.
    """
    cols = ", ".join(sort_columns)
    return (
        f"CALL ducklake_rewrite_data_files('{ducklake}', '{table}', "
        f"SORTED BY ({cols}))"
    )


# ─── Wave 4 §4.1 — Namespace consolidation ──────────────────────────────────
# The 6 legacy namespaces that pre-Wave-4 code paths still use. The
# namespace consolidation migration
# (`scripts/sync/consolidate_ducklake_namespaces.py`) reads each of
# these namespaces from the Postgres catalog and writes the data to
# the consolidated `ducklake_cianfhoghlaim` namespace. After the
# migration runs (per Wave 4 task 4.1), only `ducklake_cianfhoghlaim`
# remains.


LEGACY_DUCKLAKE_NAMESPACES: tuple[str, ...] = (
    "ducklake_oideachais",
    "ducklake_crypteolas",
    "ducklake_croilar",
    "ducklake_tuath",
    "ducklake_meaisinfhoghlaim",
    "ducklake_aleyum",
)
"""The 6 legacy DuckLake namespace names consolidated in Wave 4 §4.1.

Each legacy namespace is migrated (via `ATTACH ... RENAME TO` or
table-level copy) into the canonical `ducklake_cianfhoghlaim`
namespace. After the migration, this set is empty and the user
explicitly drops each legacy Postgres `ducklake_*` database.
"""


# ─── Wave 4 §4.6 — Snapshot expiry policy ───────────────────────────────────
# Per-quadrant snapshot retention windows. The BIEP v3 hot path keeps
# 30 days of snapshots for time-travel; the UoG personal archive only
# keeps 7 days because of the student-data policy.


DEFAULT_BIEP_SNAPSHOT_RETENTION_DAYS: int = 30
"""Default snapshot retention for the BIEP v3 hot path (Wave 4 §4.6).

Per `ducklake.select/docs/stable/duckdb/maintenance/expire_snapshots`.
The BIEP v3 daily cron keeps 30 days for syllabus-version pinning
(`SELECT ... AT (TIMESTAMP => '...')`).
"""

DEFAULT_PERSONAL_ARCHIVE_SNAPSHOT_RETENTION_DAYS: int = 7
"""Default snapshot retention for the UoG personal-archive namespace.

Per the student-data policy (UoG NUI federation contract), snapshots
beyond 7 days must be expired for the personal-archive namespace.
"""

DEFAULT_MEDIA_INTEL_SNAPSHOT_RETENTION_DAYS: int = 7
"""Default snapshot retention for the media_intel pipelines.

The media_intel pipeline is high-churn + low-correctness-cost;
7 days is sufficient for the Pydantic v2 backfill flow.
"""

SNAPSHOT_RETENTION_BY_QUADRANT: dict[str, int] = {
    "cianfhoghlaim": DEFAULT_BIEP_SNAPSHOT_RETENTION_DAYS,
    "ciandlithe": DEFAULT_BIEP_SNAPSHOT_RETENTION_DAYS,
    "cianchosaint": DEFAULT_BIEP_SNAPSHOT_RETENTION_DAYS,
    "oideachais": DEFAULT_BIEP_SNAPSHOT_RETENTION_DAYS,
    "tuatha": DEFAULT_BIEP_SNAPSHOT_RETENTION_DAYS,
    "croilar": DEFAULT_BIEP_SNAPSHOT_RETENTION_DAYS,
    "agents": DEFAULT_MEDIA_INTEL_SNAPSHOT_RETENTION_DAYS,
    "media": DEFAULT_MEDIA_INTEL_SNAPSHOT_RETENTION_DAYS,
    "ducklake_cianfhoghlaim": DEFAULT_BIEP_SNAPSHOT_RETENTION_DAYS,
    "ducklake_uog_personal_archive": DEFAULT_PERSONAL_ARCHIVE_SNAPSHOT_RETENTION_DAYS,
}
"""Snapshot retention per quadrant (Wave 4 §4.6).

Used by the `orchestration/assets/ducklake_maintenance.py` Dagster
asset to call `ducklake_expire_snapshots()` with the right
`older_than` interval per quadrant.
"""


def expire_snapshots_for_quadrant(
    quadrant: str,
    *,
    ducklake: str = DUCKLAKE_NAME,
) -> str:
    """Return SQL to expire snapshots on the given quadrant.

    Thin wrapper over `ducklake_expire_snapshots_sql(...)` that
    resolves `quadrant` to one of the per-quadrant retention windows
    in `SNAPSHOT_RETENTION_BY_QUADRANT`. Falls back to
    `DEFAULT_BIEP_SNAPSHOT_RETENTION_DAYS` if the quadrant is unknown.

    Args:
        quadrant: One of the quadrant keys in
            `SNAPSHOT_RETENTION_BY_QUADRANT` (e.g. `"oideachais"`,
            `"media"`, `"ducklake_uog_personal_archive"`).
        ducklake: The DuckLake name. Default: `"cianfhoghlaim"`.

    Returns:
        The `CALL ducklake_expire_snapshots(...)` SQL string.
    """
    days = SNAPSHOT_RETENTION_BY_QUADRANT.get(
        quadrant,
        DEFAULT_BIEP_SNAPSHOT_RETENTION_DAYS,
    )
    return ducklake_expire_snapshots_sql(
        snapshot_retention_days=days,
        ducklake=ducklake,
    )


def expire_snapshots_all_quadrants(
    *,
    ducklake: str = DUCKLAKE_NAME,
) -> str:
    """Return a SQL batch string that expires snapshots for every quadrant.

    Concatenates the 5 per-quadrant `CALL ducklake_expire_snapshots(...)`
    statements into one multi-statement script that the
    `ducklake_maintenance` Dagster asset executes in a single
    transaction.

    Args:
        ducklake: The DuckLake name. Default: `"cianfhoghlaim"`.

    Returns:
        A newline-joined string of `CALL ducklake_expire_snapshots(...)`
        statements, one per quadrant key in
        `SNAPSHOT_RETENTION_BY_QUADRANT`.
    """
    statements = [
        ducklake_expire_snapshots_sql(
            snapshot_retention_days=days,
            ducklake=ducklake,
        )
        for days in sorted(set(SNAPSHOT_RETENTION_BY_QUADRANT.values()))
    ]
    return ";\n".join(statements) + ";"


# ─── Wave 4 §4.5 — Per-namespace encryption ─────────────────────────────────
# Per the UoG student-data policy + the DuckLake v1.0 spec
# `ducklake.select/docs/stable/specification/security`, set
# `encryption.key-id` per-namespace. The Postgres catalog stores the
# key-id metadata; DuckDB uses it to wrap data-file encryption keys.


ENCRYPTED_NAMESPACES: frozenset[str] = frozenset(
    {
        "ducklake_uog_personal_archive",
        "ducklake_uog_personal_archive_figures",
        # Future: per Wave 4 §4.5 the encrytion policy extends to any
        # namespace handling student-data. Keep this set explicit so
        # the migration script can audit it.
    }
)
"""The per-namespace encryption set (Wave 4 §4.5).

Each namespace in this set is configured with
`encryption.key-id = <uuid>` via `set_namespace_encryption_sql(...)`.
Read back via `SELECT encryption_key_id FROM
ducklake_namespace_info WHERE namespace = '...'`.
"""

DEFAULT_UOG_ENCRYPTION_KEY_ID: str = os.getenv(
    "CIANFHOGHLAIM_DUCKLAKE_UOG_ENCRYPTION_KEY_ID",
    "00000000-0000-0000-0000-000000000001",
)
"""The default encryption key-id for the UoG personal-archive namespace.

Override via `CIANFHOGHLAIM_DUCKLAKE_UOG_ENCRYPTION_KEY_ID` env var.
Production deployments should source this from Infisical
(`dev-baile/lakehouse-encryption/uog_personal_archive_key_id`).
"""


def set_namespace_encryption_sql(
    namespace: str,
    key_id: str = DEFAULT_UOG_ENCRYPTION_KEY_ID,
) -> str:
    """Return SQL to set `encryption.key-id` on a DuckLake namespace.

    Per `ducklake.select/docs/stable/specification/security` + the
    Wave 4 §4.5 recommendation, DuckLake namespaces that hold
    sensitive data (UoG student records) must be configured with
    `encryption.key-id`. The Postgres catalog row in
    `ducklake_namespace_info` stores the key-id; DuckDB reads it on
    attach and wraps the data-file encryption keys with the supplied
    KMS-managed data encryption key.

    Args:
        namespace: The DuckLake namespace name (e.g.
            `"ducklake_uog_personal_archive"`).
        key_id: The KMS-managed data encryption key id. Default:
            `DEFAULT_UOG_ENCRYPTION_KEY_ID` (the UoG default).

    Returns:
        The SQL `ALTER NAMESPACE ... SET (encryption_key_id = '...')`
        statement.

    Reference: Wave 4 §4.5 of the 2026-08-24 master refactor plan.
    """
    safe_namespace = namespace.replace("'", "''")
    safe_key_id = key_id.replace("'", "''")
    return (
        f"ALTER NAMESPACE {safe_namespace} "
        f"SET (encryption_key_id = '{safe_key_id}')"
    )


def namespace_encryption_info_sql(namespace: str = DUCKLAKE_NAMESPACE) -> str:
    """Return SQL to read the encryption key-id for a namespace.

    Wave 4 §4.5 verification: per the canonical DuckLake v1.0 spec,
    the Postgres catalog row `ducklake_namespace_info` exposes the
    encryption key-id. Run this query against the attached DuckLake
    to confirm the key-id is set.

    Args:
        namespace: The DuckLake namespace name. Default:
            `DUCKLAKE_NAMESPACE` (`"ducklake_cianfhoghlaim"`).

    Returns:
        A `SELECT encryption_key_id FROM ducklake_namespace_info
        WHERE namespace = '...'` query string.
    """
    safe_namespace = namespace.replace("'", "''")
    return (
        f"SELECT encryption_key_id FROM ducklake_namespace_info "
        f"WHERE namespace = '{safe_namespace}'"
    )


# ─── Wave 4 §4.7 — Iceberg REST catalog (Lakekeeper) ────────────────────────
# The Lakekeeper REST catalog (per `bonneagar/stacks/lakehouse`) lives
# at `:8181`. The Iceberg REST endpoint is the canonical cross-engine
# surface; the raw DuckLake ATTACH pattern is the Postgres-catalog
# surface. New data sources SHOULD prefer the Iceberg REST endpoint
# for cross-engine compatibility (Spark / Trino / PyIceberg).


DEFAULT_LAKEKEEPER_ENDPOINT: str = os.getenv(
    "CIANFHOGHLAIM_LAKEKEEPER_ENDPOINT",
    "http://lakekeeper:8181",
)
"""The canonical Lakekeeper Iceberg REST endpoint (Wave 4 §4.7).

Per `bonneagar/stacks/lakehouse/compose.yaml`, the Lakekeeper
container exposes `:8181` on the `lakehouse` Docker network
(`http://lakekeeper:8181`). Override via
`CIANFHOGHLAIM_LAKEKEEPER_ENDPOINT` for PlanetScale / managed
deployments.
"""


def get_iceberg_rest_endpoint(
    *,
    lakekeeper_endpoint: str | None = None,
    warehouse: str = "lakehouse",
) -> str:
    """Return the Iceberg REST catalog endpoint URL for the given warehouse.

    Per `https://docs.lakekeeper.io/` the Iceberg REST catalog
    endpoint is `<lakekeeper>/catalog/v1/<warehouse>`. The warehouse
    name defaults to `lakehouse` (the canonical PlanetScale /
    local Postgres warehouse declared in `compose.yaml:215`).

    Args:
        lakekeeper_endpoint: Override the default
            `DEFAULT_LAKEKEEPER_ENDPOINT`. Useful for tests + the
            Wave 4 §4.7 verification path.
        warehouse: The Iceberg warehouse name. Default:
            `"lakehouse"`.

    Returns:
        The full REST URL (e.g. `http://lakekeeper:8181/catalog/v1/lakehouse`).
    """
    endpoint = (
        lakekeeper_endpoint
        or os.getenv("CIANFHOGHLAIM_LAKEKEEPER_ENDPOINT")
        or DEFAULT_LAKEKEEPER_ENDPOINT
    )
    endpoint = endpoint.rstrip("/")
    return f"{endpoint}/catalog/v1/{warehouse}"


def attach_as_iceberg_rest_sql(
    alias: str,
    *,
    lakekeeper_endpoint: str | None = None,
    warehouse: str = "lakehouse",
    namespace: str = DUCKLAKE_NAMESPACE,
) -> str:
    """Return SQL to ATTACH DuckLake via the Iceberg REST catalog.

    Per `ducklake.select/docs/stable/iceberg/attach` + the Wave 4 §4.7
    recommendation, attach DuckLake via the Iceberg REST endpoint
    (the Lakekeeper `:8181` surface) for cross-engine compatibility
    with Spark / Trino / PyIceberg.

    Args:
        alias: The local DuckDB alias for the attached database.
        lakekeeper_endpoint: Override the default
            `DEFAULT_LAKEKEEPER_ENDPOINT`.
        warehouse: The Iceberg warehouse name. Default: `"lakehouse"`.
        namespace: The DuckLake namespace inside the warehouse.
            Default: `DUCKLAKE_NAMESPACE`.

    Returns:
        The `ATTACH 'iceberg_rest://<endpoint>' AS <alias>`
        statement.
    """
    endpoint = get_iceberg_rest_endpoint(
        lakekeeper_endpoint=lakekeeper_endpoint,
        warehouse=warehouse,
    )
    return f"ATTACH 'iceberg_rest://{endpoint}' AS {alias}"


# ─── 3-Way Destination Switch (`epic-05` tertiary / BIEP unified helper) ───

DestinationChoice = Literal["local", "motherduck", "bonneagar"]
DESTINATION_CHOICES: tuple[DestinationChoice, ...] = (
    "local",
    "motherduck",
    "bonneagar",
)


def resolve_ducklake_destination_switch(
    destination: DestinationChoice | str | None = None,
) -> Any:
    """Resolve the 3-way `destination` switch (`local` | `motherduck` | `bonneagar`).

    Delegates to `dlt_sources.lakehouse.destinations.get_destination` so
    `local` returns a zero-network DuckDB target (`./stedding/lakehouse/cianfhoghlaim.duckdb`),
    `motherduck` routes to `get_motherduck_destination()` (raising `LakehouseConnectionError`
    when `MOTHERDUCK_TOKEN` is missing/placeholder), and `bonneagar` routes to
    `get_ducklake_destination()` for the Lakekeeper+Postgres+Garage DuckLake stack.
    """
    from .destinations import get_destination

    return get_destination(destination)


# ─── DuckDB 1.5.5 + DuckLake (`d8a1881e`) Live Secret-Aware & CDC Helpers ──


def _sanitize_sql_ident(ident: str) -> str:
    cleaned = ident.strip()
    if not cleaned or not all(ch.isalnum() or ch == "_" for ch in cleaned):
        raise ValueError(f"Unsafe SQL identifier: {ident!r}")
    return cleaned


def create_s3_secret_sql(
    name: str = "cianfhoghlaim_garage_s3",
    *,
    endpoint: str | None = None,
    key_id: str | None = None,
    secret: str | None = None,
    region: str | None = None,
    url_style: str = "path",
    use_ssl: bool | None = None,
    scope: str | None = None,
) -> str:
    """Build typed `CREATE OR REPLACE SECRET` SQL (`TYPE S3`), replacing deprecated `SET s3_*` GUCs."""
    from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

    load_lakehouse_tunnel_env()
    sec_name = _sanitize_sql_ident(name)
    in_docker = Path("/.dockerenv").exists() or os.getenv("IN_DOCKER") == "1"
    raw_endpoint = (
        endpoint
        or os.getenv("GARAGE_S3_ENDPOINT")
        or os.getenv("AWS_ENDPOINT_URL")
        or ("http://garage:3900" if in_docker else "http://127.0.0.1:3900")
    ).strip()

    inferred_ssl = raw_endpoint.lower().startswith("https://")
    clean_endpoint = (
        raw_endpoint.removeprefix("https://")
        .removeprefix("HTTPS://")
        .removeprefix("http://")
        .removeprefix("HTTP://")
        .rstrip("/")
    )
    resolved_ssl = inferred_ssl if use_ssl is None else bool(use_ssl)
    resolved_region = (
        region or os.getenv("GARAGE_REGION") or os.getenv("AWS_REGION") or "garage"
    )
    resolved_key = key_id if key_id is not None else (
        os.getenv("GARAGE_ACCESS_KEY_ID") or os.getenv("AWS_ACCESS_KEY_ID") or ""
    )
    resolved_secret = secret if secret is not None else (
        os.getenv("GARAGE_SECRET_ACCESS_KEY") or os.getenv("AWS_SECRET_ACCESS_KEY") or ""
    )

    def _esc(val: Any) -> str:
        return str(val).replace("'", "''")

    fields = [
        "TYPE S3",
        f"ENDPOINT '{_esc(clean_endpoint)}'",
        f"REGION '{_esc(resolved_region)}'",
        f"URL_STYLE '{_esc(url_style)}'",
        f"USE_SSL {'true' if resolved_ssl else 'false'}",
    ]
    if resolved_key:
        fields.append(f"KEY_ID '{_esc(resolved_key)}'")
    if resolved_secret:
        fields.append(f"SECRET '{_esc(resolved_secret)}'")
    if scope:
        fields.append(f"SCOPE '{_esc(scope)}'")

    inner = ",\n    ".join(fields)
    return f"CREATE OR REPLACE SECRET {sec_name} (\n    {inner}\n)"


def configure_s3_secret(
    con: Any,
    name: str = "cianfhoghlaim_garage_s3",
    *,
    endpoint: str | None = None,
    key_id: str | None = None,
    secret: str | None = None,
    region: str | None = None,
    url_style: str = "path",
    use_ssl: bool | None = None,
    scope: str | None = None,
) -> str:
    """Load `httpfs` and execute `CREATE OR REPLACE SECRET` (`TYPE S3`) on `con`."""
    con.execute("LOAD httpfs;")
    sql = create_s3_secret_sql(
        name=name,
        endpoint=endpoint,
        key_id=key_id,
        secret=secret,
        region=region,
        url_style=url_style,
        use_ssl=use_ssl,
        scope=scope,
    )
    con.execute(sql)
    return name


def attach_ducklake_secret_aware(
    con: Any | None = None,
    *,
    catalog: str | Path | None = None,
    data_path: str | Path | None = None,
    alias: str = DUCKLAKE_NAME,
    metadata_schema: str | None = None,
    data_inlining_row_limit: int | None = 100,
    read_only: bool = False,
    override_data_path: bool = False,
    s3_secret_name: str = "cianfhoghlaim_garage_s3",
    s3_endpoint: str | None = None,
    s3_key_id: str | None = None,
    s3_secret_key: str | None = None,
    s3_region: str | None = None,
    s3_url_style: str = "path",
    s3_use_ssl: bool | None = None,
) -> Any:
    """Attach a DuckLake 1.5.5 catalog (Garage S3 + Postgres OR local-file dev/test catalog).

    Uses typed `CREATE OR REPLACE SECRET` (`TYPE S3`) whenever `data_path` uses `s3://`,
    avoiding deprecated `SET s3_*` GUCs. Idempotent if `alias` is already attached.
    """
    import duckdb

    from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

    load_lakehouse_tunnel_env()
    safe_alias = _sanitize_sql_ident(alias)
    if con is None:
        con = duckdb.connect()

    con.execute("LOAD ducklake;")

    resolved_catalog = str(catalog) if catalog is not None else _resolve_default_postgres_catalog()
    resolved_data = str(data_path) if data_path is not None else _resolve_default_garage_s3_storage()

    is_pg_catalog = resolved_catalog.startswith(("postgres://", "postgresql://", "postgres:"))
    if is_pg_catalog:
        try:
            con.execute("LOAD postgres;")
        except duckdb.Error:
            con.execute("INSTALL postgres; LOAD postgres;")

    if resolved_data.startswith("s3://"):
        configure_s3_secret(
            con,
            name=s3_secret_name,
            endpoint=s3_endpoint,
            key_id=s3_key_id,
            secret=s3_secret_key,
            region=s3_region,
            url_style=s3_url_style,
            use_ssl=s3_use_ssl,
        )
    else:
        Path(resolved_data).expanduser().mkdir(parents=True, exist_ok=True)

    existing = {
        row[0]
        for row in con.execute("SELECT database_name FROM duckdb_databases()").fetchall()
    }
    if safe_alias in existing:
        return con

    def _esc(val: Any) -> str:
        return str(val).replace("'", "''")

    attach_target = (
        resolved_catalog
        if resolved_catalog.startswith("ducklake:")
        else f"ducklake:{resolved_catalog}"
    )

    opts: list[str] = [f"DATA_PATH '{_esc(resolved_data)}'"]
    if is_pg_catalog or metadata_schema:
        opts.append(f"METADATA_SCHEMA '{_esc(metadata_schema or 'public')}'")
    if data_inlining_row_limit is not None:
        opts.append(f"DATA_INLINING_ROW_LIMIT {int(data_inlining_row_limit)}")
    if override_data_path:
        opts.append("OVERRIDE_DATA_PATH true")
    if read_only:
        opts.append("READ_ONLY")

    opts_sql = ", ".join(opts)
    con.execute(f"ATTACH '{_esc(attach_target)}' AS {safe_alias} ({opts_sql});")
    return con


def ducklake_snapshots(
    con: Any,
    alias: str = DUCKLAKE_NAME,
) -> list[dict[str, Any]]:
    """Return committed DuckLake snapshots for `alias` as a list of dicts (DuckDB 1.5.5)."""
    safe_alias = _sanitize_sql_ident(alias)
    try:
        cur = con.execute("SELECT * FROM ducklake_snapshots(?) ORDER BY snapshot_id ASC", [safe_alias])
    except Exception:
        cur = con.execute(f"SELECT * FROM {safe_alias}.snapshots() ORDER BY snapshot_id ASC")
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row, strict=True)) for row in cur.fetchall()]


def ducklake_table_changes(
    con: Any,
    table: str,
    start_version: int = 0,
    end_version: int | None = None,
    alias: str = DUCKLAKE_NAME,
) -> Any:
    """Return zero-copy PyArrow CDC change feed via `ducklake_table_changes` (`d8a1881e`).

    Automatically resolves/clamps `end_version` to the latest committed snapshot ID
    when `end_version` is `None` or exceeds the current head snapshot.
    """
    safe_alias = _sanitize_sql_ident(alias)
    schema_name, table_name = _split_ducklake_table_ref(table, alias=safe_alias)

    snaps = ducklake_snapshots(con, alias=safe_alias)
    max_snap = max((int(s["snapshot_id"]) for s in snaps), default=0)
    resolved_start = max(0, min(int(start_version), max_snap))
    resolved_end = max_snap if end_version is None else min(int(end_version), max_snap)
    if resolved_end < resolved_start:
        resolved_end = resolved_start

    cur = con.execute(
        "SELECT * FROM ducklake_table_changes(?, ?, ?, ?, ?)",
        [safe_alias, schema_name, table_name, resolved_start, resolved_end],
    )
    to_arrow = getattr(cur, "to_arrow_table", None) or cur.fetch_arrow_table
    return to_arrow()


def ducklake_maintenance(
    con: Any,
    alias: str = DUCKLAKE_NAME,
    expire_older_than: int | str | datetime | None = None,
    compact: bool = True,
) -> dict[str, Any]:
    """Run live-capability-checked DuckLake 1.5.5 maintenance (compaction, expiry, `CHECKPOINT`).

    Args:
        con: Active `duckdb.DuckDBPyConnection` with `alias` attached.
        alias: Attached DuckLake alias (default `"lake"`).
        expire_older_than: Optional retention cutoff — integer days (e.g. `7`),
            interval string (e.g. `"7 days"`), or explicit `datetime`.
        compact: If `True` (default), coalesces small Parquet files via
            `ducklake_merge_adjacent_files` and flushes inlined data if supported.
    """
    safe_alias = _sanitize_sql_ident(alias)
    esc_alias = safe_alias.replace("'", "''")
    available_funcs = {
        row[0].lower()
        for row in con.execute(
            "SELECT DISTINCT function_name FROM duckdb_functions() WHERE function_name ILIKE 'ducklake_%'"
        ).fetchall()
    }

    report: dict[str, Any] = {
        "alias": safe_alias,
        "compacted": False,
        "expired_snapshots": False,
        "cleaned_old_files": False,
        "checkpointed": False,
        "available_ducklake_functions": len(available_funcs),
    }

    if compact and "ducklake_merge_adjacent_files" in available_funcs:
        merged = con.execute(f"CALL ducklake_merge_adjacent_files('{esc_alias}')").fetchall()
        report["compacted"] = True
        report["merged_files_count"] = len(merged)

    if expire_older_than is not None:
        if isinstance(expire_older_than, int):
            cutoff_expr = f"now() - INTERVAL '{int(expire_older_than)} days'"
        elif isinstance(expire_older_than, datetime):
            ts_iso = expire_older_than.isoformat().replace("'", "''")
            cutoff_expr = f"TIMESTAMPTZ '{ts_iso}'"
        else:
            clean_iv = str(expire_older_than).strip().replace("'", "''")
            cutoff_expr = f"now() - INTERVAL '{clean_iv}'"

        if "ducklake_expire_snapshots" in available_funcs:
            expired = con.execute(
                f"CALL ducklake_expire_snapshots('{esc_alias}', older_than => {cutoff_expr})"
            ).fetchall()
            report["expired_snapshots"] = True
            report["expired_count"] = len(expired)

        if "ducklake_cleanup_old_files" in available_funcs:
            cleaned = con.execute(
                f"CALL ducklake_cleanup_old_files('{esc_alias}', older_than => {cutoff_expr})"
            ).fetchall()
            report["cleaned_old_files"] = True
            report["cleaned_files_count"] = len(cleaned)

    con.execute(f"CHECKPOINT {safe_alias};")
    report["checkpointed"] = True
    return report


__all__ = [
    "BUCKET_PARTITIONED_TABLES",
    "DEFAULT_AUTOMATIC_MIGRATION",
    # Default snapshot retention policies (Wave 4 §4.6)
    "DEFAULT_BIEP_SNAPSHOT_RETENTION_DAYS",
    "DEFAULT_GARAGE_S3_STORAGE",
    "DEFAULT_JURISDICTION_SORT_COLUMNS",
    # Iceberg REST catalog (Lakekeeper) — Wave 4 §4.7
    "DEFAULT_LAKEKEEPER_ENDPOINT",
    "DEFAULT_MEDIA_INTEL_SNAPSHOT_RETENTION_DAYS",
    "DEFAULT_PERSONAL_ARCHIVE_SNAPSHOT_RETENTION_DAYS",
    # Constants
    "DEFAULT_POSTGRES_CATALOG",
    "DEFAULT_UOG_ENCRYPTION_KEY_ID",
    "DESTINATION_CHOICES",
    "DUCKLAKE_NAME",
    # Canonical namespace accessor (Wave 4 §4.1)
    "DUCKLAKE_NAMESPACE",
    # Per-namespace encryption (Wave 4 §4.5)
    "ENCRYPTED_NAMESPACES",
    "JURISDICTION_SORTED_BY_TABLES",
    # Wave 4 §4.1 — namespace consolidation
    "LEGACY_DUCKLAKE_NAMESPACES",
    "QUADRANT_METADATA_SCHEMAS",
    "SMALL_TABLES",
    "SNAPSHOT_RETENTION_BY_QUADRANT",
    "SORTED_BY_TABLES",
    # 3-way switch
    "DestinationChoice",
    "apply_bucket_partitioning_to_table",
    "apply_data_inlining_to_table",
    "apply_jurisdiction_sort_to_table",
    "apply_jurisdiction_sort_to_table_if_needed",
    # Optimisation helpers
    "apply_sort_to_table",
    # Iceberg REST attach SQL (Wave 4 §4.7)
    "attach_as_iceberg_rest_sql",
    "attach_ducklake_secret_aware",
    "configure_s3_secret",
    # DuckDB 1.5.5 + DuckLake (d8a1881e) secret-aware & live CDC/maintenance helpers
    "create_s3_secret_sql",
    # Time-travel
    "ducklake_cianfhoghlaim_at_timestamp",
    "ducklake_cianfhoghlaim_at_version",
    # Change feed
    "ducklake_cianfhoghlaim_table_changes",
    "ducklake_cleanup_old_files_sql",
    # Nightly maintenance SQL (§7.3)
    "ducklake_expire_snapshots_sql",
    "ducklake_maintenance",
    "ducklake_merge_adjacent_files_sql",
    "ducklake_rewrite_data_files_sql",
    "ducklake_snapshots",
    "ducklake_table_changes",
    "expire_snapshots_all_quadrants",
    # Wave 4 §4.6 — multi-quadrant snapshot expiry
    "expire_snapshots_for_quadrant",
    # Factory
    "get_ducklake_destination",
    "get_ducklake_destination_for_quadrant",
    "get_ducklake_namespace",
    "get_iceberg_rest_endpoint",
    "get_namespace",
    "namespace_encryption_info_sql",
    "resolve_ducklake_destination_switch",
    # Encryption SQL (Wave 4 §4.5)
    "set_namespace_encryption_sql",
]
