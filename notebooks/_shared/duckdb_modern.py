"""Modern DuckDB 1.5.5 + DuckLake 1.0 helper substrate for Marimo and Colab notebooks.

Eliminates deprecated ``SET s3_*`` GUCs and ``.df()`` / ``fetch_arrow_table()`` overhead in
favour of:
  - Typed ``CREATE OR REPLACE SECRET`` S3 credentials (Garage S3, R2, GCS, AWS)
  - ``ATTACH 'ducklake:...'`` with ``DATA_INLINING_ROW_LIMIT`` warm-tier micro-insert buffering
  - Zero-copy PyArrow ``to_arrow_table()`` result streaming
  - Live capability-checked ``ducklake_snapshots``, ``ducklake_flush_inlined_data``, and
    ``ducklake_merge_adjacent_files`` maintenance helpers
  - Runtime-aware **ROM (20 TB Drive) -> Warm Intermediary Zone -> Hot RAM** tier introspection
"""

from __future__ import annotations

import os
import re
import shutil
import sys
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa

_SAFE_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

__all__ = [
    "attach_ducklake_catalog",
    "compact_ducklake",
    "configure_s3_secret",
    "connect_modern_duckdb",
    "describe_memory_tier",
    "list_snapshots",
    "query_arrow",
]


def _validate_ident(ident: str, label: str = "identifier") -> str:
    if not _SAFE_IDENT_RE.match(ident):
        raise ValueError(f"Unsafe SQL {label}: {ident!r}")
    return ident


def _sql_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _detect_plane() -> str:
    if "google.colab" in sys.modules or os.environ.get("COLAB_RELEASE_TAG") or os.environ.get("COLAB_GPU") is not None:
        return "colab"
    if sys.platform == "darwin":
        return "local_mac"
    return "oci_remote"


def connect_modern_duckdb(
    threads: int | None = None,
    memory_limit: str | None = None,
    temp_dir: str | Path | None = None,
    load_ducklake: bool = True,
) -> duckdb.DuckDBPyConnection:
    """Open an in-memory DuckDB 1.5.5+ connection with modern settings and zero deprecated GUCs."""
    con = duckdb.connect(":memory:")

    if threads is not None:
        if int(threads) < 1:
            raise ValueError(f"threads must be >= 1, got {threads!r}")
        con.execute(f"SET threads = {int(threads)};")

    if memory_limit is not None:
        con.execute(f"SET memory_limit = {_sql_quote(str(memory_limit))};")

    if temp_dir is not None:
        resolved_tmp = Path(temp_dir).expanduser()
        resolved_tmp.mkdir(parents=True, exist_ok=True)
        con.execute(f"SET temp_directory = {_sql_quote(str(resolved_tmp))};")

    if load_ducklake:
        try:
            con.execute("LOAD ducklake;")
        except duckdb.Error:
            con.execute("INSTALL ducklake;")
            con.execute("LOAD ducklake;")

    try:
        con.execute("LOAD httpfs;")
    except duckdb.Error:
        pass

    return con


def configure_s3_secret(
    con: duckdb.DuckDBPyConnection,
    name: str,
    endpoint: str,
    key_id: str,
    secret: str,
    region: str = "garage",
    use_ssl: bool = False,
    url_style: str = "path",
    scope: str | None = None,
) -> str:
    """Register an S3 credential via ``CREATE OR REPLACE SECRET`` (replaces deprecated ``SET s3_*`` GUCs)."""
    safe_name = _validate_ident(name, "secret name")
    if url_style not in ("path", "vhost"):
        raise ValueError(f"url_style must be 'path' or 'vhost', got {url_style!r}")

    clean_endpoint = endpoint.strip()
    effective_ssl = bool(use_ssl)
    if clean_endpoint.startswith("https://"):
        clean_endpoint = clean_endpoint.removeprefix("https://").rstrip("/")
        effective_ssl = True
    elif clean_endpoint.startswith("http://"):
        clean_endpoint = clean_endpoint.removeprefix("http://").rstrip("/")

    clauses = [
        "TYPE S3",
        f"KEY_ID {_sql_quote(key_id)}",
        f"SECRET {_sql_quote(secret)}",
        f"ENDPOINT {_sql_quote(clean_endpoint)}",
        f"REGION {_sql_quote(region)}",
        f"URL_STYLE {_sql_quote(url_style)}",
        f"USE_SSL {'true' if effective_ssl else 'false'}",
    ]
    if scope:
        clauses.append(f"SCOPE {_sql_quote(scope)}")

    con.execute(f"CREATE OR REPLACE SECRET {safe_name} ({', '.join(clauses)});")
    return safe_name


def attach_ducklake_catalog(
    con: duckdb.DuckDBPyConnection,
    catalog_uri: str | Path,
    data_path: str | Path | None = None,
    alias: str = "lake",
    data_inlining_row_limit: int = 100,
    override_data_path: bool = False,
    read_only: bool = False,
) -> str:
    """Attach a DuckLake 1.0 catalog (local file, SQLite, or Postgres) with warm-tier row inlining."""
    safe_alias = _validate_ident(alias, "catalog alias")
    raw_uri = str(catalog_uri)
    dl_target = raw_uri if raw_uri.startswith("ducklake:") else f"ducklake:{raw_uri}"

    options: list[str] = []
    if data_path is not None:
        options.append(f"DATA_PATH {_sql_quote(str(data_path))}")
    if read_only:
        options.append("READ_ONLY")
    else:
        if int(data_inlining_row_limit) >= 0:
            options.append(f"DATA_INLINING_ROW_LIMIT {int(data_inlining_row_limit)}")
        options.append(f"OVERRIDE_DATA_PATH {'true' if override_data_path else 'false'}")

    opt_sql = f" ({', '.join(options)})" if options else ""
    con.execute(f"ATTACH IF NOT EXISTS {_sql_quote(dl_target)} AS {safe_alias}{opt_sql};")
    return safe_alias


def query_arrow(
    con: duckdb.DuckDBPyConnection,
    sql: str,
    params: Sequence[Any] | Mapping[str, Any] | None = None,
) -> pa.Table:
    """Execute ``sql`` and return a zero-copy ``pyarrow.Table`` without deprecated ``fetch_arrow_table()``."""
    cur = con.execute(sql, params) if params is not None else con.execute(sql)
    if hasattr(cur, "to_arrow_table"):
        return cur.to_arrow_table()
    return cur.fetch_arrow_table()


def list_snapshots(
    con: duckdb.DuckDBPyConnection,
    alias: str = "lake",
) -> list[dict[str, Any]]:
    """Return ordered DuckLake snapshot metadata dicts for ``alias``."""
    safe_alias = _validate_ident(alias, "catalog alias")
    try:
        cur = con.execute(
            "SELECT * FROM ducklake_snapshots(?) ORDER BY snapshot_id ASC;",
            [safe_alias],
        )
    except duckdb.Error:
        cur = con.execute(f"SELECT * FROM {safe_alias}.snapshots() ORDER BY snapshot_id ASC;")
    cols = [desc[0] for desc in cur.description]
    return [dict(zip(cols, row, strict=True)) for row in cur.fetchall()]


def _available_ducklake_functions(con: duckdb.DuckDBPyConnection) -> set[str]:
    rows = con.execute(
        """
        SELECT DISTINCT function_name
        FROM duckdb_functions()
        WHERE lower(function_name) LIKE 'ducklake_%'
        """
    ).fetchall()
    return {str(r[0]) for r in rows}


def compact_ducklake(
    con: duckdb.DuckDBPyConnection,
    alias: str = "lake",
    *,
    flush_inlined: bool = True,
    expire_older_than: str | None = None,
    cleanup_old_files: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Flush warm-inlined rows and compact adjacent Parquet files using live-checked DuckLake 1.0 calls."""
    safe_alias = _validate_ident(alias, "catalog alias")
    available = _available_ducklake_functions(con)

    flushed: list[dict[str, Any]] = []
    if flush_inlined and "ducklake_flush_inlined_data" in available and not dry_run:
        cur = con.execute(f"CALL ducklake_flush_inlined_data({_sql_quote(safe_alias)});")
        cols = [d[0] for d in (cur.description or [])]
        flushed = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()] if cols else []

    compacted: list[dict[str, Any]] = []
    if "ducklake_merge_adjacent_files" in available and not dry_run:
        cur = con.execute(f"CALL ducklake_merge_adjacent_files({_sql_quote(safe_alias)});")
        cols = [d[0] for d in (cur.description or [])]
        compacted = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()] if cols else []

    expired: list[dict[str, Any]] = []
    if expire_older_than and "ducklake_expire_snapshots" in available:
        dry_sql = "true" if dry_run else "false"
        cur = con.execute(
            f"CALL ducklake_expire_snapshots({_sql_quote(safe_alias)}, "
            f"older_than => CAST({_sql_quote(expire_older_than)} AS TIMESTAMPTZ), "
            f"dry_run => {dry_sql});"
        )
        cols = [d[0] for d in (cur.description or [])]
        expired = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()] if cols else []

    cleaned: list[dict[str, Any]] = []
    if cleanup_old_files and "ducklake_cleanup_old_files" in available:
        dry_sql = "true" if dry_run else "false"
        cur = con.execute(
            f"CALL ducklake_cleanup_old_files({_sql_quote(safe_alias)}, dry_run => {dry_sql});"
        )
        cols = [d[0] for d in (cur.description or [])]
        cleaned = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()] if cols else []

    return {
        "alias": safe_alias,
        "dry_run": dry_run,
        "flushed_inlined": flushed,
        "compacted_files": compacted,
        "expired_snapshots": expired,
        "cleaned_files": cleaned,
        "capabilities_detected": sorted(
            fn
            for fn in (
                "ducklake_flush_inlined_data",
                "ducklake_merge_adjacent_files",
                "ducklake_expire_snapshots",
                "ducklake_cleanup_old_files",
                "ducklake_table_changes",
            )
            if fn in available
        ),
    }


def describe_memory_tier() -> dict[str, Any]:
    """Return ROM / Warm Intermediary Zone / Hot RAM architecture telemetry for the active plane."""
    plane = _detect_plane()
    tmp_root = Path(tempfile.gettempdir())
    disk_usage = shutil.disk_usage(tmp_root)

    hot_ram_desc = {
        "local_mac": "MacBook M4 Max 48 GiB Unified Metal RAM (:8888 Gemma 4 + in-memory DuckDB 1.5.5 + PyArrow zero-copy)",
        "colab": "Google Colab AI Ultra GPU/TPU VRAM + System RAM (in-memory DuckDB 1.5.5 + PyArrow zero-copy, Zone-A public only)",
        "oci_remote": "arm1-oci 24 GiB Ampere RAM (14 GiB free) + PlanetScale PS-5 (:6543 PgBouncer hot coordination leases)",
    }[plane]

    return {
        "active_plane": plane,
        "duckdb_version": duckdb.__version__,
        "pyarrow_version": pa.__version__,
        "scratch_temp_dir": str(tmp_root),
        "scratch_free_gib": round(disk_usage.free / (1024**3), 2),
        "tiers": {
            "rom_cold_20tb": {
                "role": "Immutable write-once / append-mostly bulk archive (ROM)",
                "zone_a_public": "archive-raw:cianfhoghlaim_raw/public/... (/content/drive in Colab)",
                "zone_b_private": "archive-crypt:... (AES/XSalsa20 zero-knowledge; keys NEVER in Colab or Modal)",
            },
            "warm_intermediary_cache": {
                "role": "Bounded TTL staging & micro-insert coalescing between ROM and Hot RAM",
                "surfaces": [
                    "DuckLake DATA_INLINING_ROW_LIMIT (100..500) coalescing small inserts before Parquet flush",
                    "arm1-oci Garage S3 (:3900) short-TTL staging & hot s3://ducklake/ + s3://lance/ buckets",
                    f"Ephemeral local scratch ({tmp_root}) auto-pruned on Stage D promotion",
                ],
            },
            "hot_ram_compute": {
                "role": "Sub-millisecond vectorized OLAP, GPU tensor training/inference & lock-free lease claiming",
                "active_surface": hot_ram_desc,
                "oltp_coordinator": "PlanetScale PS-5 (:6543 PgBouncer, <50 MB handoff_ledger + <5 MB source_registry_public)",
            },
        },
    }
