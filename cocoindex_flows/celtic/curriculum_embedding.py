"""Celtic curriculum + mythology + grammar + morphology — CocoIndex v1 App.

Embeds the 6 Celtic-language curricula (Irish, Scottish Gaelic, Welsh,
Manx, Cornish, Breton) into LanceDB via the shared ``EMBEDDER``.

LanceDB table: ``cianfhoghlaim.celtic.curriculum_chunks``.
Reads from:
- ``cianfhoghlaim.celtic.curriculum.{irish,scottish_gaelic,welsh,breton,manx,cornish}``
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

logger = structlog.get_logger(__name__)

TABLE_NAME = "cianfhoghlaim.celtic.curriculum_chunks"

CELTIC_CURRICULUM_DUCKLAKE_TABLES = {
    "irish": "cianfhoghlaim.celtic.curriculum.irish",
    "scottish_gaelic": "cianfhoghlaim.celtic.curriculum.scottish_gaelic",
    "welsh": "cianfhoghlaim.celtic.curriculum.welsh",
    "breton": "cianfhoghlaim.celtic.curriculum.breton",
    "manx": "cianfhoghlaim.celtic.curriculum.manx",
    "cornish": "cianfhoghlaim.celtic.curriculum.cornish",
}


def _read_ducklake_table(table: str) -> list[dict[str, Any]]:
    try:
        import duckdb  # type: ignore[import-not-found]
    except ImportError:
        return []
    db_path = os.environ.get("DUCKDB_PATH", "/tmp/cianfhoghlaim.duckdb")
    if not os.path.exists(db_path):
        return []
    try:
        con = duckdb.connect(db_path, read_only=True)
        rows = con.execute(f"SELECT * FROM {table}").fetchall()
        columns = [d[0] for d in con.description]
        return [dict(zip(columns, r, strict=False)) for r in rows]
    except Exception:
        return []


@dataclass
class CelticCurriculumChunk:
    """One chunked + embedded Celtic curriculum spec."""

    chunk_id: str
    language: str  # "irish" | "scottish_gaelic" | "welsh" | "breton" | "manx" | "cornish"
    nation_code: str
    education_level: str  # "primary" | "secondary" | "higher"
    year_levels: str  # comma-separated
    curriculum_body: str
    framework_name: str
    framework_name_native: str | None
    content_text: str
    embedding: Annotated[NDArray, EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_celtic_curriculum(
        row: dict[str, Any],
        language: str,
        target: Any | None = None,
    ) -> CelticCurriculumChunk | None:
        if not row:
            return None
        content_text = str(row.get("content_text", ""))[:5000]
        framework_name = str(row.get("framework_name", ""))
        embedder = coco.use_context(EMBEDDER)
        vector = await embedder.embed(
            f"{framework_name}\n{content_text}".strip(),
            prompt_name="Document",
        )
        chunk = CelticCurriculumChunk(
            chunk_id=f"celtic_curriculum:{language}:{framework_name}",
            language=language,
            nation_code=str(row.get("nation_code", "")),
            education_level=str(row.get("education_level", "primary")),
            year_levels=str(row.get("year_levels", "")),
            curriculum_body=str(row.get("curriculum_body", "")),
            framework_name=framework_name,
            framework_name_native=row.get("framework_name_native"),
            content_text=content_text,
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
                CelticCurriculumChunk, primary_key=["chunk_id"]
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="content_text")
        for language, table in CELTIC_CURRICULUM_DUCKLAKE_TABLES.items():
            for row in _read_ducklake_table(table):
                await process_celtic_curriculum(row, language, target)

    app = coco.App(
        coco.AppConfig(name="CelticCurriculumEmbeddingApp"),
        app_main,
    )
    CelticCurriculumEmbeddingApp = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    CelticCurriculumEmbeddingApp = None  # type: ignore[assignment]


async def mount_celtic_curriculum_chunks_table() -> Any:
    if not COCOINDEX_AVAILABLE:
        return None
    target = await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            CelticCurriculumChunk, primary_key=["chunk_id"]
        ),
    )
    logger.info("celtic_curriculum_chunks_mounted", table=TABLE_NAME, dim=EMBED_DIM)
    return target


__all__ = [
    "CELTIC_CURRICULUM_DUCKLAKE_TABLES",
    "COCOINDEX_AVAILABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "TABLE_NAME",
    "CelticCurriculumChunk",
    "CelticCurriculumEmbeddingApp",
    "app",
    "mount_celtic_curriculum_chunks_table",
    "process_celtic_curriculum",
    "shared_lifespan",
]
