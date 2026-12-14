"""Dúchas National Folklore Collection — CocoIndex v1 App.

Embeds Dúchas manuscript pages and 5-level bounding boxes into LanceDB via the
shared ``EMBEDDER``.

Mounts TWO LanceDB tables:
1. ``cianfhoghlaim.language.duchas_chunks`` — page-level summaries
2. ``cianfhoghlaim.language.duchas_bboxes`` — 5-level bbox child table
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

CHUNKS_TABLE_NAME = "cianfhoghlaim.language.duchas_chunks"
BBOXES_TABLE_NAME = "cianfhoghlaim.language.duchas_bboxes"

DUCHAS_DUCKLAKE_TABLES = {
    "manuscripts": "cianfhoghlaim.celtic.duchas.manuscripts",
    "bboxes": "cianfhoghlaim.celtic.duchas.bboxes",
    "transcriptions": "cianfhoghlaim.celtic.duchas.transcriptions",
}


def _read_ducklake_table(table: str) -> list[dict[str, Any]]:
    """Read rows from a Dúchas DuckLake table via the local DuckDB destination."""
    try:
        import duckdb  # type: ignore[import-not-found]
    except ImportError:
        logger.warning("duckdb_not_available_for_duchas_embedding")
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
class DuchasChunk:
    """One chunked + embedded Dúchas manuscript page."""

    chunk_id: str
    page_id: str
    collection: str  # "cbe" | "cbes" | "cbeg" | "cbef"
    volume_id: int
    page_number: int
    image_url: str
    primary_language: str
    ga_text: str
    en_translation: str
    topic_codes: str  # comma-separated HandbookTopicCode values
    transcription_confidence: float
    embedding: Annotated[NDArray, EMBEDDER]


@dataclass
class DuchasBoundingBoxRow:
    """One row from the 5-level bounding box child table."""

    bbox_id: str
    page_id: str
    level: str  # "page" | "region" | "sentence" | "word" | "letter"
    parent_bbox_id: str | None
    x1: int
    y1: int
    x2: int
    y2: int
    text: str | None
    ga_text: str | None
    en_translation: str | None
    confidence: float | None
    handwritten: bool
    embedding: Annotated[NDArray, EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_duchas_manuscript(
        row: dict[str, Any],
        target: Any | None = None,
    ) -> DuchasChunk | None:
        """Process one Dúchas manuscript row into a chunked + embedded DuchasChunk."""
        if not row:
            return None
        page_id = row.get("page_id", "unknown")
        ga_text = str(row.get("ga_text", ""))
        en_translation = str(row.get("en_translation", ""))
        text = f"{ga_text} / {en_translation}".strip(" /")
        embedder = coco.use_context(EMBEDDER)
        vector = await embedder.embed(text, prompt_name="Document")
        chunk = DuchasChunk(
            chunk_id=f"duchas:{page_id}",
            page_id=str(page_id),
            collection=str(row.get("collection", "cbes")),
            volume_id=int(row.get("volume_id", 0)),
            page_number=int(row.get("page_number", 0)),
            image_url=str(row.get("image_url", "")),
            primary_language=str(row.get("primary_language", "ga")),
            ga_text=ga_text,
            en_translation=en_translation,
            topic_codes=str(row.get("topic_codes", "")),
            transcription_confidence=float(row.get("transcription_confidence", 0.0)),
            embedding=vector,
        )
        if target is not None:
            target.declare_row(row=chunk)
        return chunk

    @coco.fn(memo=True)
    async def process_duchas_bbox(
        row: dict[str, Any],
        target: Any | None = None,
    ) -> DuchasBoundingBoxRow | None:
        """Process one Dúchas bbox row into a chunked + embedded DuchasBoundingBoxRow."""
        if not row:
            return None
        text_val = row.get("text") or row.get("ga_text") or row.get("en_translation") or ""
        embedder = coco.use_context(EMBEDDER)
        vector = await embedder.embed(str(text_val), prompt_name="Document")
        bbox = DuchasBoundingBoxRow(
            bbox_id=str(row.get("bbox_id", "")),
            page_id=str(row.get("page_id", "")),
            level=str(row.get("level", "page")),
            parent_bbox_id=row.get("parent_bbox_id"),
            x1=int(row.get("x1", 0)),
            y1=int(row.get("y1", 0)),
            x2=int(row.get("x2", 0)),
            y2=int(row.get("y2", 0)),
            text=row.get("text"),
            ga_text=row.get("ga_text"),
            en_translation=row.get("en_translation"),
            confidence=row.get("confidence"),
            handwritten=bool(row.get("handwritten", False)),
            embedding=vector,
        )
        if target is not None:
            target.declare_row(row=bbox)
        return bbox

    @coco.fn
    async def app_main() -> None:
        chunks_target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=CHUNKS_TABLE_NAME,
            table_schema=await coco_lancedb.TableSchema.from_class(
                DuchasChunk, primary_key=["chunk_id"]
            ),
        )
        chunks_target.declare_vector_index(column="embedding")
        chunks_target.declare_fts_index(column="ga_text")

        bboxes_target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=BBOXES_TABLE_NAME,
            table_schema=await coco_lancedb.TableSchema.from_class(
                DuchasBoundingBoxRow, primary_key=["bbox_id"]
            ),
        )
        bboxes_target.declare_vector_index(column="embedding")

        for row in _read_ducklake_table(DUCHAS_DUCKLAKE_TABLES["manuscripts"]):
            await process_duchas_manuscript(row, chunks_target)
        for row in _read_ducklake_table(DUCHAS_DUCKLAKE_TABLES["bboxes"]):
            await process_duchas_bbox(row, bboxes_target)

    app = coco.App(
        coco.AppConfig(name="DuchasEmbeddingApp"),
        app_main,
    )
    DuchasEmbeddingApp = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    DuchasEmbeddingApp = None  # type: ignore[assignment]


async def mount_duchas_chunks_table() -> Any:
    """Mount the Dúchas page-level summaries LanceDB table."""
    if not COCOINDEX_AVAILABLE:
        logger.warning("cocoindex_v1_not_available: duchas_chunks_mount_skipped")
        return None
    target = await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=CHUNKS_TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            DuchasChunk, primary_key=["chunk_id"]
        ),
    )
    logger.info("duchas_chunks_mounted", table=CHUNKS_TABLE_NAME, dim=EMBED_DIM)
    return target


async def mount_duchas_bboxes_table() -> Any:
    """Mount the Dúchas 5-level bbox child LanceDB table."""
    if not COCOINDEX_AVAILABLE:
        logger.warning("cocoindex_v1_not_available: duchas_bboxes_mount_skipped")
        return None
    target = await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=BBOXES_TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            DuchasBoundingBoxRow, primary_key=["bbox_id"]
        ),
    )
    logger.info("duchas_bboxes_mounted", table=BBOXES_TABLE_NAME, dim=EMBED_DIM)
    return target


__all__ = [
    "BBOXES_TABLE_NAME",
    "CHUNKS_TABLE_NAME",
    "COCOINDEX_AVAILABLE",
    "DUCHAS_DUCKLAKE_TABLES",
    "EMBED_DIM",
    "EMBED_MODEL",
    "DuchasBoundingBoxRow",
    "DuchasChunk",
    "DuchasEmbeddingApp",
    "app",
    "mount_duchas_bboxes_table",
    "mount_duchas_chunks_table",
    "process_duchas_bbox",
    "process_duchas_manuscript",
    "shared_lifespan",
]
