"""Canonical DuckLake & offline scrape reader for CocoIndex 1.4 domain flows.

Unifies DuckLake (`lake.<schema>.<table>` via `cianfhoghlaim.dlt_common.lakehouse_connection`),
local DuckDB lakehouse files (`DUCKDB_PATH`, `OOG_LOCAL_DUCKDB_PATH`, `stedding/lakehouse/*.duckdb`),
and read-only `/Users/cianmacandeisigh/dev/leabharlann` / `stedding/ingest_queue` corpora.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[2]


def resolve_stedding_dir() -> Path:
    """Resolve the gitignored `stedding/` directory without mutating external trees."""
    env_root = os.getenv("CIANFHOGHLAIM_STEDDING_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve()
    local_link = _REPO_ROOT / "stedding"
    if local_link.exists():
        return local_link.resolve()
    sibling = _REPO_ROOT.parent / "stedding"
    return sibling.resolve() if sibling.exists() else local_link


def resolve_leabharlann_dir() -> Path:
    """Resolve the strictly read-only `/Users/cianmacandeisigh/dev/leabharlann` corpus root."""
    env_root = os.getenv("CIANFHOGHLAIM_LEABHARLANN_ROOT") or os.getenv("LEABHARLANN_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve()
    sibling = _REPO_ROOT.parent / "leabharlann"
    return sibling.resolve() if sibling.exists() else (_REPO_ROOT / "leabharlann")


def candidate_duckdb_paths(explicit_db_path: str | Path | None = None) -> list[Path]:
    """Return ordered candidate local DuckDB files when attached DuckLake catalog is offline."""
    candidates: list[Path] = []
    if explicit_db_path:
        candidates.append(Path(explicit_db_path).expanduser())
    for env_var in ("DUCKDB_PATH", "OOG_LOCAL_DUCKDB_PATH", "HIDDEN_HERITAGES_DUCKDB_PATH"):
        raw = os.getenv(env_var)
        if raw:
            candidates.append(Path(raw).expanduser())

    stedding_lh = resolve_stedding_dir() / "lakehouse"
    for name in (
        "education_curricula_public.duckdb",
        "cianfhoghlaim_central_public.duckdb",
        "local_lake.duckdb",
        "cianfhoghlaim.duckdb",
        "tuatha_workbench.duckdb",
        "hidden_heritages.duckdb",
        "ducklake.duckdb",
    ):
        candidates.append(stedding_lh / name)
    candidates.append(_REPO_ROOT / "data" / "ni_roi_secondary_lakehouse.duckdb")
    candidates.append(Path("/tmp/cianfhoghlaim.duckdb"))

    seen: set[Path] = set()
    existing: list[Path] = []
    for path in candidates:
        if path not in seen and path.is_file():
            seen.add(path)
            existing.append(path)
    return existing


def _expand_table_candidates(tables: str | Sequence[str]) -> list[str]:
    base = [tables] if isinstance(tables, str) else list(tables)
    expanded: list[str] = []
    for tbl in base:
        if not tbl:
            continue
        expanded.append(tbl)
        if not tbl.startswith("lake."):
            expanded.append(f"lake.{tbl}")
        parts = tbl.split(".")
        if len(parts) >= 3 and parts[0] == "cianfhoghlaim":
            # DLT DuckDB destination flattens `<dataset>.<table>` to `<schema>_<subschema>.<table>`
            dataset_schema = "_".join(parts[1:-1])
            leaf = parts[-1]
            expanded.append(f"{dataset_schema}.{leaf}")
            expanded.append(f"lake.{dataset_schema}.{leaf}")
            expanded.append(leaf)
    return list(dict.fromkeys(expanded))


def read_ducklake_rows(
    table_candidates: str | Sequence[str],
    *,
    db_path: str | Path | None = None,
    where_sql: str = "",
    params: Sequence[Any] | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Read rows from DuckLake (primary) or local DuckDB fallback (read-only).

    Tries attached DuckLake via `cianfhoghlaim.dlt_common.lakehouse_connection` first
    when no explicit `db_path` override is supplied, then falls back across local
    DuckDB files in `stedding/lakehouse/`. Returns `[]` cleanly when offline/empty.
    """
    expanded = _expand_table_candidates(table_candidates)
    where_fragment = f" WHERE {where_sql}" if where_sql.strip() else ""
    limit_fragment = f" LIMIT {int(limit)}" if limit is not None else ""
    query_params = list(params) if params is not None else []

    if db_path is None:
        try:
            from cianfhoghlaim.dlt_common import lakehouse_connection

            with lakehouse_connection(
                attach_lance=False,
                attach_lake=True,
                read_only=True,
            ) as con:
                for table in expanded:
                    try:
                        sql = f"SELECT * FROM {table}{where_fragment}{limit_fragment}"
                        rows = con.execute(sql, query_params).fetchall()
                        cols = [desc[0] for desc in (con.description or [])]
                        if rows or cols:
                            return [dict(zip(cols, r, strict=False)) for r in rows]
                    except Exception:
                        continue
        except Exception as exc:
            logger.debug("ducklake_catalog_attach_unavailable", error=str(exc))

    try:
        import duckdb
    except ImportError:
        logger.warning("duckdb_not_installed")
        return []

    for candidate_db in candidate_duckdb_paths(db_path):
        try:
            con = duckdb.connect(str(candidate_db), read_only=True)
            try:
                for table in expanded:
                    try:
                        sql = f"SELECT * FROM {table}{where_fragment}{limit_fragment}"
                        rows = con.execute(sql, query_params).fetchall()
                        cols = [desc[0] for desc in (con.description or [])]
                        if rows:
                            return [dict(zip(cols, r, strict=False)) for r in rows]
                    except Exception:
                        continue
            finally:
                con.close()
        except Exception as exc:
            logger.debug("local_duckdb_probe_failed", db_path=str(candidate_db), error=str(exc))

    return []


__all__ = [
    "candidate_duckdb_paths",
    "read_ducklake_rows",
    "resolve_leabharlann_dir",
    "resolve_stedding_dir",
]
