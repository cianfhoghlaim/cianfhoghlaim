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

import hashlib
import json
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
_ZONE_B_FORBIDDEN_MARKERS: tuple[str, ...] = (
    "stedding",
    "dlithe_vault",
    "chosaint_vault",
    "identity",
)

__all__ = [
    "assert_zone_a_safe_path",
    "attach_ducklake_catalog",
    "compact_ducklake",
    "compute_jev_prompt_hash",
    "configure_colab_ducklake_jev",
    "configure_local_jev_extension",
    "configure_s3_secret",
    "connect_modern_duckdb",
    "describe_memory_tier",
    "list_snapshots",
    "prefilter_for_structured_extraction",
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


def assert_zone_a_safe_path(path_str: str | Path) -> Path:
    """Resolve symlinks (e.g. ``./stedding -> ../stedding``) and block Zone-B paths from cloud System-1 APIs."""
    resolved = Path(path_str).expanduser().resolve()
    parts_lower = {p.lower() for p in resolved.parts}
    if any(marker in parts_lower for marker in _ZONE_B_FORBIDDEN_MARKERS):
        raise PermissionError(
            f"ZERO-EGRESS VIOLATION: Zone-B path '{resolved}' cannot be queried with cloud System-1 APIs."
        )
    return resolved


def compute_jev_prompt_hash(model_id: str, question_spec: Mapping[str, Any]) -> str:
    """Hash pinned model version + normalized question spec so prompt edits invalidate cached probabilities."""
    payload = json.dumps(
        {"model": model_id, "spec": dict(question_spec)},
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def configure_colab_ducklake_jev(
    con: duckdb.DuckDBPyConnection,
    ducklake_dsn: str,
    typesafe_api_key: str,
    drive_cache_dir: str | Path = "/content/drive/MyDrive/cianfhoghlaim_raw/public/_jev_cache",
    jev_model: str = "jev-1.16.0",
    inlining_limit: int = 100,
    alias: str = "oideachais",
) -> None:
    """Attach DuckLake 1.0 + signed ``querio_jev`` extension backed by a persistent Drive TSV cache.

    Overrides ``querio_jev``'s default ``jev-1.13.0`` pin with ``jev-1.16.0`` (LTSafe).
    NOTE: ``querio_jev`` and ``jev`` (judoaseeta) are **mutually exclusive** in the same
    DuckDB process due to overlapping ``jev_prob`` / ``jev_score`` / ``jev_*`` symbols.
    """
    safe_alias = _validate_ident(alias, "catalog alias")
    cache_dir = assert_zone_a_safe_path(drive_cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    tsv_path = _sql_quote(str(cache_dir / "querio_jev_answers.tsv"))
    safe_key = _sql_quote(typesafe_api_key.strip())
    safe_model = _sql_quote(jev_model)

    con.execute("INSTALL ducklake; LOAD ducklake;")
    con.execute("INSTALL querio_jev FROM community; LOAD querio_jev;")
    attach_ducklake_catalog(
        con,
        ducklake_dsn,
        alias=safe_alias,
        data_inlining_row_limit=inlining_limit,
    )
    con.execute(f"CREATE OR REPLACE SECRET colab_jev (TYPE jev, API_KEY {safe_key});")
    con.execute(f"SET jev_model = {safe_model};")
    con.execute(f"SET jev_cache_path = {tsv_path};")
    con.execute("SET jev_concurrency = 32;")
    con.execute("SET jev_on_error = 'null';")

    con.execute(f"""
        CREATE SCHEMA IF NOT EXISTS {safe_alias}.system1_cache;
        CREATE TABLE IF NOT EXISTS {safe_alias}.system1_cache.chunk_judgments (
            content_sha256 VARCHAR NOT NULL,
            jev_prompt_hash VARCHAR NOT NULL,
            jev_model_version VARCHAR NOT NULL,
            jev_backend VARCHAR NOT NULL,
            noul_prob DOUBLE,
            choice_label VARCHAR,
            jev_confidence DOUBLE,
            raw_decision_json VARCHAR,
            judged_at TIMESTAMPTZ DEFAULT now()
        );
    """)


def configure_local_jev_extension(
    con: duckdb.DuckDBPyConnection,
    *,
    api_url: str = "http://127.0.0.1:8891/v1/systemone",
    jev_model: str = "pplx-decider-flash",
    batch_size: int = 20,
    max_rows_per_statement: int = 5000,
    zone_b_airgapped: bool = True,
) -> None:
    """Configure the community ``jev`` extension (judoaseeta) on a **separate** DuckDB connection.

    Use this session for struct-predicate filtering (``jev(row, prompt, threshold)``) or custom
    local ``/v1/systemone`` endpoints. Never load ``jev`` in the same DuckDB process as
    ``querio_jev`` (symbol collision on ``jev_prob`` / ``jev_score`` / ``jev_*`` settings).
    When ``zone_b_airgapped=True``, sets ``enable_external_access = false`` in DuckDB.
    """
    if int(batch_size) < 1 or int(batch_size) > 25:
        raise ValueError(
            f"batch_size must be in [1, 25] to avoid packing accuracy loss, got {batch_size!r}"
        )
    con.execute("INSTALL jev FROM community; LOAD jev;")
    con.execute(f"SET jev_api_url = {_sql_quote(api_url)};")
    con.execute(f"SET jev_model = {_sql_quote(jev_model)};")
    con.execute(f"SET jev_batch_size = {int(batch_size)};")
    con.execute(f"SET jev_max_rows_per_statement = {int(max_rows_per_statement)};")
    if zone_b_airgapped:
        con.execute("SET enable_external_access = false;")


def prefilter_for_structured_extraction(
    con: duckdb.DuckDBPyConnection,
    source_relation_sql: str,
    condition_prompt: str,
    *,
    jev_model: str = "jev-1.16.0",
    min_noul_prob: float = 0.65,
    flush_threshold: int = 250,
    max_rows: int | None = None,
    alias: str = "oideachais",
) -> pa.Table:
    """Evaluate uncached chunks once via Jev Noul, materialize into DuckLake, and return survivors as Arrow.

    Uses a ``LEFT ANTI JOIN`` against ``<alias>.system1_cache.chunk_judgments`` keyed by
    ``(sha256(trim(chunk_text)), jev_prompt_hash)``. When ``max_rows`` is set, wraps the input
    in ``WITH bounded_sample AS MATERIALIZED (... LIMIT N)`` so DuckDB's 2,048-row vector chunks
    cannot prefetch and bill rows past the limit.
    """
    safe_alias = _validate_ident(alias, "catalog alias")
    prompt_hash = compute_jev_prompt_hash(
        jev_model, {"type": "noul", "instructions": condition_prompt}
    )
    escaped_prompt = _sql_quote(condition_prompt)
    limit_sql = f" LIMIT {int(max_rows)}" if max_rows is not None else ""
    if max_rows is not None and int(max_rows) < 1:
        raise ValueError(f"max_rows must be >= 1 when specified, got {max_rows!r}")

    bounded_cte = f"WITH bounded_sample AS MATERIALIZED ({source_relation_sql}{limit_sql})"

    delta_row = con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _uncached_delta AS
        {bounded_cte}
        SELECT DISTINCT
            sha256(trim(src.chunk_text)) AS content_sha256,
            src.chunk_text
        FROM bounded_sample AS src
        LEFT ANTI JOIN {safe_alias}.system1_cache.chunk_judgments AS j
          ON j.content_sha256 = sha256(trim(src.chunk_text))
         AND j.jev_prompt_hash = {_sql_quote(prompt_hash)}
        WHERE src.chunk_text IS NOT NULL
          AND length(trim(src.chunk_text)) >= 40;
        SELECT count(*) FROM _uncached_delta;
    """).fetchone()
    delta_count = int(delta_row[0]) if delta_row else 0

    if delta_count > 0:
        con.execute(f"""
            INSERT INTO {safe_alias}.system1_cache.chunk_judgments
                (content_sha256, jev_prompt_hash, jev_model_version, jev_backend, noul_prob, jev_confidence)
            SELECT
                content_sha256,
                {_sql_quote(prompt_hash)} AS jev_prompt_hash,
                {_sql_quote(jev_model)} AS jev_model_version,
                'querio_jev' AS jev_backend,
                p AS noul_prob,
                1.0 - 2.0 * least(p, 1.0 - p) AS jev_confidence
            FROM (
                SELECT content_sha256, jev_prob(chunk_text, {escaped_prompt}) AS p
                FROM _uncached_delta
            )
            WHERE p IS NOT NULL;
        """)
        if delta_count >= int(flush_threshold):
            available = _available_ducklake_functions(con)
            if "ducklake_flush_inlined_data" in available:
                con.execute(
                    f"CALL ducklake_flush_inlined_data({_sql_quote(safe_alias)}, "
                    "schema_name => 'system1_cache', table_name => 'chunk_judgments');"
                )

    return query_arrow(
        con,
        f"""
        {bounded_cte}
        SELECT
            src.*,
            j.noul_prob,
            j.jev_confidence,
            j.jev_prompt_hash
        FROM bounded_sample AS src
        JOIN {safe_alias}.system1_cache.chunk_judgments AS j
          ON j.content_sha256 = sha256(trim(src.chunk_text))
         AND j.jev_prompt_hash = {_sql_quote(prompt_hash)}
        WHERE j.noul_prob >= {float(min_noul_prob)};
        """,
    )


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
