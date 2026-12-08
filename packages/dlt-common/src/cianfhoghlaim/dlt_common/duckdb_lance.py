"""Canonical DuckDB <-> DuckLake 1.0 <-> Lance Namespace federation helpers.

Follows the latest 2026 LanceDB + DuckDB best practices:
- Prefer ``ATTACH '<uri>' AS lance_ns (TYPE LANCE)`` over raw ``__lance_scan()`` paths.
- Use ``TYPE lance`` DuckDB secrets for S3/Garage object storage rather than generic ``TYPE s3``.
- Push filters down into SQL against attached ``lance_ns.main.<table>`` relations and use
  ``lance_fts()`` / ``_hybrid_score`` for hybrid vector + BM25 RRF queries.
"""
from __future__ import annotations

import logging
import os
from contextlib import contextmanager
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import duckdb

logger = logging.getLogger(__name__)

DEFAULT_LANCE_URI = os.getenv("CIANFHOGHLAIM_LANCEDB_URI", "./stedding/lancedb")
DEFAULT_DUCKLAKE_DSN = os.getenv(
    "BIEP_REGISTRY_URI",
    "ducklake:postgres:host=localhost port=5433 dbname=ducklake_cianfhoghlaim",
)


def attach_lance_namespace(
    con: duckdb.DuckDBPyConnection,
    lance_uri: str | None = None,
    *,
    alias: str = "lance_ns",
    s3_scope: str | None = None,
) -> str:
    """Install/load the DuckDB ``lance`` extension and ATTACH a Lance Namespace."""
    uri = lance_uri or DEFAULT_LANCE_URI
    con.execute("INSTALL lance; LOAD lance;")
    if uri.startswith("s3://"):
        scope = s3_scope or uri.rsplit("/", 1)[0] + "/"
        con.execute(
            f"""
            CREATE OR REPLACE SECRET {alias}_s3 (
                TYPE lance,
                PROVIDER credential_chain,
                SCOPE '{scope}'
            );
            """
        )
    con.execute(f"ATTACH '{uri}' AS {alias} (TYPE LANCE);")
    return alias


def attach_ducklake(
    con: duckdb.DuckDBPyConnection,
    dsn: str | None = None,
    *,
    alias: str = "lake",
    read_only: bool = False,
) -> str:
    """Install/load ``ducklake`` and ATTACH the canonical DuckLake 1.0 catalog."""
    target = dsn or DEFAULT_DUCKLAKE_DSN
    con.execute("INSTALL ducklake; LOAD ducklake;")
    ro = " (READ_ONLY)" if read_only else ""
    con.execute(f"ATTACH '{target}' AS {alias}{ro};")
    return alias


@contextmanager
def lakehouse_connection(
    *,
    db_path: str | Path = ":memory:",
    lance_uri: str | None = None,
    ducklake_dsn: str | None = None,
    attach_lance: bool = True,
    attach_lake: bool = False,
    read_only: bool = False,
) -> Iterator[duckdb.DuckDBPyConnection]:
    """Context-managed DuckDB connection with optional Lance Namespace & DuckLake attachments."""
    con = duckdb.connect(str(db_path))
    try:
        if attach_lance:
            try:
                attach_lance_namespace(con, lance_uri=lance_uri)
            except Exception as exc:  # noqa: BLE001
                logger.warning("lakehouse_connection: lance attach skipped (%s)", exc)
        if attach_lake:
            try:
                attach_ducklake(con, dsn=ducklake_dsn, read_only=read_only)
            except Exception as exc:  # noqa: BLE001
                logger.warning("lakehouse_connection: ducklake attach skipped (%s)", exc)
        yield con
    finally:
        con.close()


def connect_lance_namespace(
    backend: str | None = None,
    *,
    root_uri: str | None = None,
    rest_uri: str | None = None,
) -> Any:
    """Connect to a Lance Namespace (`dir` for local dev, `rest` for Lakekeeper)."""
    resolved_backend = (backend or os.getenv("LANCE_NAMESPACE_BACKEND", "dir")).lower()
    if resolved_backend == "rest":
        uri = rest_uri or os.getenv(
            "LANCE_NAMESPACE_REST_URI", "http://lakehouse-lance-namespace:8182"
        )
        properties = {"uri": uri}
    else:
        uri = root_uri or DEFAULT_LANCE_URI
        properties = {"root": uri}

    try:
        import lance_namespace  # type: ignore[import-untyped]

        logger.info("Connecting Lance Namespace backend=%s properties=%s", resolved_backend, properties)
        return lance_namespace.connect(resolved_backend, properties)
    except ImportError:
        import lancedb  # type: ignore[import-untyped]

        logger.info("lance-namespace not installed; falling back to lancedb.connect(%s)", uri)
        return lancedb.connect(uri)


__all__ = [
    "DEFAULT_DUCKLAKE_DSN",
    "DEFAULT_LANCE_URI",
    "attach_ducklake",
    "attach_lance_namespace",
    "connect_lance_namespace",
    "lakehouse_connection",
]
