"""Dúchas National Folklore Collection — CocoIndex 1.4 App."""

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

CHUNKS_TABLE_NAME = "cianfhoghlaim.language.duchas_chunks"
BBOXES_TABLE_NAME = "cianfhoghlaim.language.duchas_bboxes"

DUCHAS_DUCKLAKE_TABLES = {
    "manuscripts": (
        "cianfhoghlaim.celtic.duchas.manuscripts",
        "duchas_folklore.manuscripts",
        "duchas_folklore",
    ),
    "bboxes": (
        "cianfhoghlaim.celtic.duchas.bboxes",
        "duchas_images.bboxes",
        "duchas_images",
    ),
}


@dataclass
class DuchasChunk:
    """One chunked + embedded Dúchas manuscript page."""

    __coco_memo_type_id__ = "cianfhoghlaim.cultural_heritage.DuchasChunk/v1"

    chunk_id: str
    page_id: str
    collection: str
    volume_id: int
    page_number: int
    image_url: str
    primary_language: str
    ga_text: str
    en_translation: str
    topic_codes: str
    transcription_confidence: float
    embedding: Annotated[NDArray[Any], EMBEDDER]


@dataclass
class DuchasBoundingBoxRow:
    """One row from the 5-level bounding box child table."""

    __coco_memo_type_id__ = "cianfhoghlaim.cultural_heritage.DuchasBoundingBoxRow/v1"

    bbox_id: str
    page_id: str
    level: str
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
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_duchas_manuscript(
        row: dict[str, Any],
        target: Any | None = None,
    ) -> DuchasChunk | None:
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
            volume_id=int(row.get("volume_id", 0) or 0),
            page_number=int(row.get("page_number", 0) or 0),
            image_url=str(row.get("image_url", "")),
            primary_language=str(row.get("primary_language", "ga")),
            ga_text=ga_text,
            en_translation=en_translation,
            topic_codes=str(row.get("topic_codes", "")),
            transcription_confidence=float(row.get("transcription_confidence", 0.0) or 0.0),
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
            x1=int(row.get("x1", 0) or 0),
            y1=int(row.get("y1", 0) or 0),
            x2=int(row.get("x2", 0) or 0),
            y2=int(row.get("y2", 0) or 0),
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
                DuchasChunk,
                primary_key=["chunk_id"],
            ),
        )
        chunks_target.declare_vector_index(column="embedding")
        chunks_target.declare_fts_index(column="ga_text")

        bboxes_target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=BBOXES_TABLE_NAME,
            table_schema=await coco_lancedb.TableSchema.from_class(
                DuchasBoundingBoxRow,
                primary_key=["bbox_id"],
            ),
        )
        bboxes_target.declare_vector_index(column="embedding")
        bboxes_target.declare_fts_index(column="text")

        for row in read_ducklake_rows(DUCHAS_DUCKLAKE_TABLES["manuscripts"]):
            await process_duchas_manuscript(row, chunks_target)
        for row in read_ducklake_rows(DUCHAS_DUCKLAKE_TABLES["bboxes"]):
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
    if not COCOINDEX_AVAILABLE:
        return None
    return await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=CHUNKS_TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            DuchasChunk,
            primary_key=["chunk_id"],
        ),
    )


async def mount_duchas_bboxes_table() -> Any:
    if not COCOINDEX_AVAILABLE:
        return None
    return await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=BBOXES_TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            DuchasBoundingBoxRow,
            primary_key=["bbox_id"],
        ),
    )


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
