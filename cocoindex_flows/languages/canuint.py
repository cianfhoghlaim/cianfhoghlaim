"""Canúint.ie Dialectal Irish Pronunciation — CocoIndex 1.4 App."""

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

TABLE_NAME = "cianfhoghlaim.language.canuint_chunks"

CANUINT_DUCKLAKE_TABLES = {
    "word_alignments": "cianfhoghlaim.celtic.canuint.word_alignments",
    "recordings": "cianfhoghlaim.celtic.canuint.recordings",
    "locations": "cianfhoghlaim.celtic.canuint.locations",
}


@dataclass
class CanuintChunk:
    """One chunked + embedded Canúint word alignment row."""

    __coco_memo_type_id__ = "cianfhoghlaim.languages.CanuintChunk/v1"

    chunk_id: str
    word_id: str
    dialectal_text: str
    standardized_text: str
    province: str
    location_name: str
    speaker: str | None
    start_seconds: float
    end_seconds: float
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_canuint_alignment(
        row: dict[str, Any],
        target: Any | None = None,
    ) -> CanuintChunk | None:
        if not row:
            return None
        word_id = str(row.get("word_id", ""))
        dialectal_text = str(row.get("dialectal_text", ""))
        standardized_text = str(row.get("standardized_text", ""))
        embedder = coco.use_context(EMBEDDER)
        text = f"{dialectal_text} / {standardized_text}".strip(" /")
        vector = await embedder.embed(text, prompt_name="Document")
        chunk = CanuintChunk(
            chunk_id=f"canuint:{word_id}",
            word_id=word_id,
            dialectal_text=dialectal_text,
            standardized_text=standardized_text,
            province=str(row.get("province", "connacht")),
            location_name=str(row.get("location_name", "")),
            speaker=row.get("speaker"),
            start_seconds=float(row.get("start_seconds", 0.0) or 0.0),
            end_seconds=float(row.get("end_seconds", 0.0) or 0.0),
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
                CanuintChunk,
                primary_key=["chunk_id"],
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="standardized_text")
        for row in read_ducklake_rows(CANUINT_DUCKLAKE_TABLES["word_alignments"]):
            await process_canuint_alignment(row, target)

    app = coco.App(
        coco.AppConfig(name="CanuintEmbeddingApp"),
        app_main,
    )
    CanuintEmbeddingApp = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    CanuintEmbeddingApp = None  # type: ignore[assignment]


async def mount_canuint_chunks_table() -> Any:
    if not COCOINDEX_AVAILABLE:
        return None
    return await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            CanuintChunk,
            primary_key=["chunk_id"],
        ),
    )


__all__ = [
    "CANUINT_DUCKLAKE_TABLES",
    "COCOINDEX_AVAILABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "TABLE_NAME",
    "CanuintChunk",
    "CanuintEmbeddingApp",
    "app",
    "mount_canuint_chunks_table",
    "process_canuint_alignment",
    "shared_lifespan",
]
