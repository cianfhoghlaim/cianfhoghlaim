"""Gaois + Celtic Language Pipeline — Gaois APIs CocoIndex v1 App.

Embeds the 3 Gaois linguistic API sources (Téarma + Logainm + Ainm) into
LanceDB via the shared ``EMBEDDER``.

LanceDB table: ``cianfhoghlaim.language.gaois_chunks``.
Reads from:
- ``cianfhoghlaim.celtic.gaois.tearma_terms`` (Téarma)
- ``cianfhoghlaim.celtic.gaois.logainm_places`` (Logainm)
- ``cianfhoghlaim.celtic.gaois.ainm_biographies`` (Ainm)
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    coco,
    coco_lancedb,
    shared_lifespan,
)

try:
    from observability.run_lineage import resolve_stedding_root
except ModuleNotFoundError:
    import importlib.util as _ilu
    import sys as _sys
    from pathlib import Path as _Path

    _rl_path = _Path(__file__).resolve().parents[2] / "observability" / "run_lineage.py"
    _spec = _ilu.spec_from_file_location("_root_observability_run_lineage", _rl_path)
    assert _spec is not None and _spec.loader is not None
    _mod = _ilu.module_from_spec(_spec)
    _sys.modules[_spec.name] = _mod
    _spec.loader.exec_module(_mod)
    resolve_stedding_root = _mod.resolve_stedding_root

logger = structlog.get_logger(__name__)

TABLE_NAME = "cianfhoghlaim.language.gaois_chunks"

GAOIS_DUCKLAKE_TABLES = {
    "tearma_terms": "cianfhoghlaim.celtic.gaois.tearma_terms",
    "tearma_education": "cianfhoghlaim.celtic.gaois.tearma_education",
    "logainm_places": "cianfhoghlaim.celtic.gaois.logainm_places",
    "ainm_biographies": "cianfhoghlaim.celtic.gaois.ainm_biographies",
}


def _read_ducklake_table(table: str) -> list[dict[str, Any]]:
    """Read rows from a Gaois DuckLake table via the local DuckDB destination."""
    try:
        import duckdb  # type: ignore[import-not-found]
    except ImportError:
        logger.warning("duckdb_not_available_for_gaois_embedding")
        return []

    db_path = os.environ.get(
        "DUCKDB_PATH",
        str(resolve_stedding_root() / "lakehouse" / "tuatha_workbench.duckdb"),
    )
    if not os.path.exists(db_path):
        return []
    try:
        con = duckdb.connect(db_path, read_only=True)
        try:
            rows = con.execute(f"SELECT * FROM {table}").fetchall()
            columns = [d[0] for d in con.description]
            return [dict(zip(columns, r, strict=False)) for r in rows]
        finally:
            con.close()
    except Exception as exc:
        logger.warning("ducklake_read_failed", table=table, error=str(exc))
        return []


@dataclass
class GaoisChunk:
    """One chunked + embedded Gaois terminology row (Téarma + Logainm + Ainm)."""

    chunk_id: str
    source_kind: str  # "tearma" | "logainm" | "ainm"
    term_en: str
    term_ga: str
    domain: str
    language: str  # "ga" | "en" | "both"
    category: str | None
    description: str
    embedding: Annotated[NDArray, EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_gaois_row(
        row: dict[str, Any],
        source_kind: str,
        target: Any | None = None,
    ) -> GaoisChunk | None:
        """Process one Gaois source row into a chunked + embedded GaoisChunk."""
        if not row:
            return None
        term_en = str(row.get("term_en", row.get("place_name", row.get("full_name", ""))))
        term_ga = str(row.get("term_ga", row.get("place_name_ga", row.get("name_ga", ""))))
        description = str(row.get("description", row.get("place_name", row.get("full_name", ""))))
        chunk_id = f"{source_kind}:{row.get('term_en', row.get('place_name', row.get('ainm_id', 'unknown')))}"
        text = f"{term_en} / {term_ga} — {description}".strip(" /—")
        embedder = coco.use_context(EMBEDDER)
        vector = await embedder.embed(text, prompt_name="Document")
        chunk = GaoisChunk(
            chunk_id=chunk_id,
            source_kind=source_kind,
            term_en=term_en,
            term_ga=term_ga,
            domain=str(row.get("domain", row.get("category", ""))),
            language=str(row.get("language", "both")),
            category=row.get("category"),
            description=description,
            embedding=vector,
        )
        if target is not None:
            target.declare_row(row=chunk)
        return chunk

    @coco.fn
    async def app_main() -> None:
        target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=TABLE_NAME,
            table_schema=await coco_lancedb.TableSchema.from_class(
                GaoisChunk, primary_key=["chunk_id"]
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="description")
        for source_kind, table in [
            ("tearma", GAOIS_DUCKLAKE_TABLES["tearma_terms"]),
            ("logainm", GAOIS_DUCKLAKE_TABLES["logainm_places"]),
            ("ainm", GAOIS_DUCKLAKE_TABLES["ainm_biographies"]),
        ]:
            for row in _read_ducklake_table(table):
                await process_gaois_row(row, source_kind, target)

    app = coco.App(
        coco.AppConfig(name="GaoisEmbeddingApp"),
        app_main,
    )
    GaoisEmbeddingApp = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    GaoisEmbeddingApp = None  # type: ignore[assignment]


async def mount_gaois_chunks_table() -> Any:
    """Mount the Gaois chunks LanceDB table on App startup."""
    if not COCOINDEX_AVAILABLE:
        logger.warning("cocoindex_v1_not_available: gaois_chunks_mount_skipped")
        return None
    target = await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            GaoisChunk, primary_key=["chunk_id"]
        ),
    )
    logger.info("gaois_chunks_mounted", table=TABLE_NAME, dim=EMBED_DIM)
    return target


__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "GAOIS_DUCKLAKE_TABLES",
    "TABLE_NAME",
    "GaoisChunk",
    "GaoisEmbeddingApp",
    "app",
    "mount_gaois_chunks_table",
    "process_gaois_row",
    "shared_lifespan",
]
