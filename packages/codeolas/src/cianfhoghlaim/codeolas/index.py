"""Bridge between Códeolas and CocoIndex 1.4 incremental indexing.

Drives ``CodeolasDocsIndex`` (mirrored docs/Wikipedia/release notes) and
``UpstreamCodeIndex`` (shallow-cloned ``clone: true`` repos) using:

- ``App.update(component_selector=...)`` when Códeolas knows the exact changed
  paths (only those components run; unchanged files aren't touched).
- ``App.update(preview=True)`` for dry-run inspection of additions & deletions.
- ``cocoindex update --live`` for debounced live watching.
- Hybrid RRF search (vector + LanceDB FTS) over ``codeolas_chunks`` /
  ``upstream_code_chunks``.
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from .paths import cocoindex_db_path, lancedb_dir, mirror_dir, repo_root, repos_dir


def _configure_env() -> tuple[Path, str]:
    """Ensure CocoIndex uses Códeolas's local LMDB + LanceDB unless overridden."""
    db = cocoindex_db_path()
    os.environ.setdefault("COCOINDEX_DB", str(db))
    uri = os.getenv("CODEOLAS_LANCEDB_URI") or str(lancedb_dir())
    # Set LANCEDB_URI before _lifespan is imported so host-side runs don't
    # try to connect to the Docker-internal `rest://lakehouse-lance-namespace:8182`.
    os.environ.setdefault("CIANFHOGHLAIM_LANCEDB_URL", uri)
    os.environ.setdefault("LANCEDB_URI", uri)
    os.environ.setdefault("CODEOLAS_MIRROR_DIR", str(mirror_dir()))
    os.environ.setdefault("CODEOLAS_REPOS_DIR", str(repos_dir()))
    return db, uri


async def _run_app_update(
    app: Any,
    *,
    selector: list[Any] | None = None,
    preview: bool = False,
    full_reprocess: bool = False,
) -> Any:
    import cocoindex as coco

    db, _ = _configure_env()
    os.environ["COCOINDEX_DB"] = str(db)
    await coco.start()
    try:
        kwargs: dict[str, Any] = {"preview": preview, "full_reprocess": full_reprocess}
        if selector:
            kwargs["component_selector"] = selector
        handle = app.update(**kwargs)
        result = await handle.result()
        return result, handle.stats()
    finally:
        await coco.stop()


def index_docs(
    changed_rel_paths: Iterable[Path | str] | None = None,
    *,
    full: bool = False,
    preview: bool = False,
    full_reprocess: bool = False,
) -> tuple[Any, Any]:
    """Run ``CodeolasDocsIndex`` incrementally (targeted via ``component_selector`` when paths given)."""
    _configure_env()
    from cocoindex_flows.infrastructure.codeolas_docs_index import (
        codeolas_docs_app,
        selector_paths,
    )

    sel = None
    if changed_rel_paths is not None and not full:
        rel_list = list(changed_rel_paths)
        if not rel_list:
            return None, None
        sel = selector_paths(rel_list, processor="process_doc")
    return asyncio.run(
        _run_app_update(
            codeolas_docs_app, selector=sel, preview=preview, full_reprocess=full_reprocess
        )
    )


def index_upstream_code(
    *,
    preview: bool = False,
    full_reprocess: bool = False,
) -> tuple[Any, Any]:
    """Run ``UpstreamCodeIndex`` incrementally over shallow-cloned repos."""
    _configure_env()
    from cocoindex_flows.infrastructure.codeolas_docs_index import upstream_code_app

    return asyncio.run(
        _run_app_update(upstream_code_app, preview=preview, full_reprocess=full_reprocess)
    )


def run_live(target: str = "docs") -> int:
    """Launch ``cocoindex update --live`` (with 1.4 per-file debounce) on mirror or repos."""
    db, _ = _configure_env()
    app_attr = "codeolas_docs_app" if target == "docs" else "upstream_code_app"
    mod = repo_root() / "cocoindex_flows" / "infrastructure" / "codeolas_docs_index.py"
    cmd = [
        sys.executable,
        "-m",
        "cocoindex.cli",
        "update",
        "--live",
        "--db",
        str(db),
        f"{mod}:{app_attr}",
    ]
    return subprocess.run(cmd, check=False).returncode


async def _search_async(
    query: str,
    *,
    table_name: str,
    domain: str | None = None,
    repo_id: str | None = None,
    limit: int = 10,
    mode: str = "hybrid",
) -> list[dict[str, Any]]:
    import lancedb

    _, uri = _configure_env()
    from cocoindex_flows._shared._lifespan import _build_embedder

    conn = await lancedb.connect_async(uri)
    table = await conn.open_table(table_name)
    conds: list[str] = []
    if domain:
        conds.append(f"domain = '{domain}'")
    if repo_id:
        conds.append(f"repo_id = '{repo_id}'")
    where = " AND ".join(conds)

    vec_rows: list[dict[str, Any]] = []
    fts_rows: list[dict[str, Any]] = []
    if mode in ("vector", "hybrid"):
        embedder = _build_embedder()
        # Use underlying embedder directly for single query outside CocoIndex runtime.
        if hasattr(embedder, "_gemma2"):
            qvec = embedder._gemma2.embed(query, role="query")
        else:
            qvec = embedder._get_model().encode(query, normalize_embeddings=True).tolist()
        s = await table.search(qvec, vector_column_name="embedding")
        if where:
            s = s.where(where)
        vec_rows = await s.limit(limit * 2 if mode == "hybrid" else limit).to_list()
        for r in vec_rows:
            r["score"] = 1.0 - float(r.get("_distance", 0.0))
    if mode in ("fts", "hybrid"):
        try:
            s = await table.search(query, query_type="fts")
            if where:
                s = s.where(where)
            fts_rows = await s.limit(limit * 2 if mode == "hybrid" else limit).to_list()
        except Exception:
            fts_rows = []

    if mode == "vector" or not fts_rows:
        return vec_rows[:limit]
    if mode == "fts":
        return fts_rows[:limit]

    k = 60.0
    scores: dict[Any, float] = {}
    by_id: dict[Any, dict[str, Any]] = {}
    for rank, r in enumerate(vec_rows, 1):
        rid = r["id"]
        scores[rid] = scores.get(rid, 0.0) + 1.0 / (k + rank)
        by_id[rid] = r
    for rank, r in enumerate(fts_rows, 1):
        rid = r["id"]
        scores[rid] = scores.get(rid, 0.0) + 1.0 / (k + rank)
        by_id.setdefault(rid, r)
    out = []
    for rid, sc in sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:limit]:
        row = dict(by_id[rid])
        row["score"] = sc
        out.append(row)
    return out


def search(
    query: str,
    *,
    scope: str = "docs",
    domain: str | None = None,
    repo_id: str | None = None,
    limit: int = 10,
    mode: str = "hybrid",
) -> list[dict[str, Any]]:
    """Hybrid (vector + FTS RRF) search over ``codeolas_chunks`` or ``upstream_code_chunks``."""
    table_name = "codeolas_chunks" if scope == "docs" else "upstream_code_chunks"
    return asyncio.run(
        _search_async(query, table_name=table_name, domain=domain, repo_id=repo_id, limit=limit, mode=mode)
    )
