"""Canonical DuckDB <-> DuckLake 1.0 <-> Lance Namespace federation helpers.

Follows the latest 2026 LanceDB + DuckDB + DuckLake 1.0 best practices:
- Enriches ``ducklake:postgres:`` URIs with ``POSTGRES_USER`` / ``POSTGRES_PASSWORD``
  (ignoring stale ``"devpassword"`` placeholders) and configures Garage S3 path-style
  ``gs3`` secrets automatically before attaching DuckLake.
- Centralizes LanceDB access around canonical ``data/lancedb`` (local embedded store)
  and ``rest://localhost:8182`` (``lakehouse-lance-namespace`` REST catalog) so DLT,
  CocoIndex, Agents, and Marimo notebooks share one unified storage spine.
"""
from __future__ import annotations

import logging
import os
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import duckdb

logger = logging.getLogger(__name__)

_IN_DOCKER = Path("/.dockerenv").exists() or os.getenv("IN_DOCKER") == "1"
_REPO_ROOT = Path(__file__).resolve().parents[5]

DEFAULT_LANCE_URI = os.getenv(
    "CIANFHOGHLAIM_LANCEDB_LOCAL_DIR",
    os.getenv("CIANFHOGHLAIM_LANCEDB_URI", str(_REPO_ROOT / "data" / "lancedb")),
)
DEFAULT_LANCE_REST_URI = os.getenv(
    "LANCE_NAMESPACE_REST_URI",
    "http://lakehouse-lance-namespace:8182" if _IN_DOCKER else "http://localhost:8182",
)
DEFAULT_DUCKLAKE_DSN = os.getenv(
    "BIEP_REGISTRY_URI",
    (
        "ducklake:postgres:host=lakehouse-postgres port=5432 dbname=ducklake_cianfhoghlaim"
        if _IN_DOCKER
        else "ducklake:postgres:host=localhost port=5433 dbname=ducklake_cianfhoghlaim"
    ),
)


def resolve_postgres_password() -> str:
    """Resolve the live Postgres password, ignoring stale ``'devpassword'`` overrides."""
    dl_pass = os.getenv("DUCKLAKE_POSTGRES_PASSWORD")
    raw_pg_pass = os.getenv("POSTGRES_PASSWORD")
    if dl_pass and not (dl_pass == "devpassword" and raw_pg_pass):
        return dl_pass
    return raw_pg_pass or dl_pass or ""


def enrich_ducklake_dsn(dsn: str) -> str:
    """Inject ``user=`` and ``password=`` into key-value ``ducklake:postgres:`` URIs."""
    if not dsn.startswith("ducklake:postgres:") or dsn.startswith("ducklake:postgres://"):
        return dsn
    parts = [dsn]
    if "user=" not in dsn:
        pg_user = os.getenv("DUCKLAKE_POSTGRES_USER") or os.getenv("POSTGRES_USER") or "lakekeeper"
        parts.append(f"user={pg_user}")
    if "password=" not in dsn:
        pg_pass = resolve_postgres_password()
        if pg_pass:
            parts.append(f"password={pg_pass}")
    return " ".join(parts)


def configure_garage_s3_secret(con: duckdb.DuckDBPyConnection) -> None:
    """Configure DuckDB path-style S3 secret for Garage S3 (host or container)."""
    key_id = os.getenv("GARAGE_ACCESS_KEY_ID") or os.getenv("AWS_ACCESS_KEY_ID")
    secret = os.getenv("GARAGE_SECRET_ACCESS_KEY") or os.getenv("AWS_SECRET_ACCESS_KEY")
    if not key_id or not secret:
        return
    default_ep = "garage:3900" if _IN_DOCKER else "localhost:3900"
    raw_ep = os.getenv("GARAGE_S3_ENDPOINT") or os.getenv("AWS_ENDPOINT_URL") or default_ep
    endpoint_no_scheme = raw_ep.replace("http://", "").replace("https://", "")
    if not _IN_DOCKER and endpoint_no_scheme.startswith("garage:"):
        endpoint_no_scheme = endpoint_no_scheme.replace("garage:", "localhost:", 1)
    region = os.getenv("GARAGE_REGION") or os.getenv("AWS_REGION") or "garage"
    try:
        con.execute("LOAD httpfs;")
    except duckdb.Error:
        try:
            con.execute("INSTALL httpfs; LOAD httpfs;")
        except duckdb.Error:
            return
    try:
        con.execute(
            f"""
            CREATE OR REPLACE SECRET gs3 (
                TYPE S3,
                PROVIDER config,
                KEY_ID '{key_id}',
                SECRET '{secret}',
                REGION '{region}',
                ENDPOINT '{endpoint_no_scheme}',
                USE_SSL false,
                URL_STYLE 'path'
            );
            """
        )
    except duckdb.Error as exc:
        logger.debug("configure_garage_s3_secret skipped: %s", exc)


def attach_lance_namespace(
    con: duckdb.DuckDBPyConnection,
    lance_uri: str | None = None,
    *,
    alias: str = "lance_ns",
    s3_scope: str | None = None,
) -> str:
    """Install/load the DuckDB ``lance`` extension and ATTACH a Lance Namespace."""
    uri = lance_uri or DEFAULT_LANCE_URI
    try:
        con.execute("LOAD lance;")
    except duckdb.Error:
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
    data_path: str = "s3://ducklake/",
) -> str:
    """Load ``postgres`` + ``ducklake``, configure Garage S3, and ATTACH DuckLake 1.0."""
    target = enrich_ducklake_dsn(dsn or DEFAULT_DUCKLAKE_DSN)
    for ext in ("postgres", "ducklake"):
        try:
            con.execute(f"LOAD {ext};")
        except duckdb.Error:
            con.execute(f"INSTALL {ext}; LOAD {ext};")
    configure_garage_s3_secret(con)
    opts: list[str] = []
    if read_only:
        opts.append("READ_ONLY")
    elif data_path:
        opts.append(f"DATA_PATH '{data_path}'")
    opt_clause = f" ({', '.join(opts)})" if opts else ""
    con.execute(f"ATTACH '{target}' AS {alias}{opt_clause};")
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
    """Context-managed DuckDB connection with optional Lance & DuckLake attachments."""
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


def open_lance_store(
    uri: str | Path | None = None,
    *,
    prefer_rest: bool = False,
) -> Any:
    """Open the canonical LanceDB store (`data/lancedb` embedded or `:8182` REST namespace)."""
    import lancedb  # type: ignore[import-untyped]

    if uri is not None:
        return lancedb.connect(str(uri))
    if prefer_rest:
        rest_health = DEFAULT_LANCE_REST_URI.rstrip("/") + "/health"
        try:
            with urllib.request.urlopen(rest_health, timeout=1.5) as resp:
                if 200 <= resp.status < 400:
                    return connect_lance_namespace("rest", rest_uri=DEFAULT_LANCE_REST_URI)
        except Exception:  # noqa: BLE001
            pass
    local_dir = Path(DEFAULT_LANCE_URI)
    local_dir.mkdir(parents=True, exist_ok=True)
    return lancedb.connect(str(local_dir))


def connect_lance_namespace(
    backend: str | None = None,
    *,
    root_uri: str | None = None,
    rest_uri: str | None = None,
) -> Any:
    """Connect to a Lance Namespace (`dir` for local dev, `rest` for Lakekeeper)."""
    resolved_backend = (backend or os.getenv("LANCE_NAMESPACE_BACKEND", "dir")).lower()
    if resolved_backend == "rest":
        uri = rest_uri or DEFAULT_LANCE_REST_URI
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

        fallback_uri = DEFAULT_LANCE_URI if resolved_backend == "rest" else uri
        logger.info("lance-namespace not installed; falling back to lancedb.connect(%s)", fallback_uri)
        return lancedb.connect(fallback_uri)


__all__ = [
    "DEFAULT_DUCKLAKE_DSN",
    "DEFAULT_LANCE_REST_URI",
    "DEFAULT_LANCE_URI",
    "attach_ducklake",
    "attach_lance_namespace",
    "configure_garage_s3_secret",
    "connect_lance_namespace",
    "enrich_ducklake_dsn",
    "lakehouse_connection",
    "open_lance_store",
    "resolve_postgres_password",
]
