"""6-Language Celtic Curriculum — CocoIndex 1.4 App."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    coco,
    coco_lancedb,
    shared_lifespan,
)
from .._shared.ducklake_source import read_ducklake_rows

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


@dataclass
class CelticCurriculumChunk:
    """One chunked + embedded Celtic curriculum spec."""

    __coco_memo_type_id__ = "cianfhoghlaim.languages.CelticCurriculumChunk/v1"

    chunk_id: str
    language: str
    nation_code: str
    education_level: str
    year_levels: str
    curriculum_body: str
    framework_name: str
    framework_name_native: str | None
    content_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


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
                CelticCurriculumChunk,
                primary_key=["chunk_id"],
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="content_text")
        for language, table in CELTIC_CURRICULUM_DUCKLAKE_TABLES.items():
            for row in read_ducklake_rows(table):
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
    return await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            CelticCurriculumChunk,
            primary_key=["chunk_id"],
        ),
    )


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
