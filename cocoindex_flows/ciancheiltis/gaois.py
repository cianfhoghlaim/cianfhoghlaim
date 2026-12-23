"""Gaois Linguistic APIs (Téarma + Logainm + Ainm) — CocoIndex 1.4 App."""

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

TABLE_NAME = "cianfhoghlaim.language.gaois_chunks"

GAOIS_DUCKLAKE_TABLES = {
    "tearma_terms": (
        "cianfhoghlaim.celtic.gaois.tearma_terms",
        "tearma_terminology.terms",
        "tearma_terminology",
    ),
    "logainm_places": (
        "cianfhoghlaim.celtic.gaois.logainm_places",
        "logainm_placenames.places",
        "logainm_placenames",
    ),
    "ainm_biographies": (
        "cianfhoghlaim.celtic.gaois.ainm_biographies",
        "ainm_biographies.biographies",
        "ainm_biographies",
    ),
}


@dataclass
class GaoisChunk:
    """One chunked + embedded Gaois terminology row (Téarma + Logainm + Ainm)."""

    __coco_memo_type_id__ = "cianfhoghlaim.languages.GaoisChunk/v1"

    chunk_id: str
    source_kind: str
    term_en: str
    term_ga: str
    domain: str
    language: str
    category: str | None
    description: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_gaois_row(
        row: dict[str, Any],
        source_kind: str,
        target: Any | None = None,
    ) -> GaoisChunk | None:
        if not row:
            return None
        term_en = str(row.get("term_en", row.get("place_name", row.get("full_name", ""))))
        term_ga = str(row.get("term_ga", row.get("place_name_ga", row.get("name_ga", ""))))
        description = str(
            row.get("description", row.get("place_name", row.get("full_name", "")))
        )
        chunk_id = (
            f"{source_kind}:"
            f"{row.get('term_en', row.get('place_name', row.get('ainm_id', 'unknown')))}"
        )
        text = f"{term_en} / {term_ga} - {description}".strip(" /-")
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
                GaoisChunk,
                primary_key=["chunk_id"],
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="description")
        for source_kind, tables in [
            ("tearma", GAOIS_DUCKLAKE_TABLES["tearma_terms"]),
            ("logainm", GAOIS_DUCKLAKE_TABLES["logainm_places"]),
            ("ainm", GAOIS_DUCKLAKE_TABLES["ainm_biographies"]),
        ]:
            for row in read_ducklake_rows(tables):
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
    if not COCOINDEX_AVAILABLE:
        return None
    return await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            GaoisChunk,
            primary_key=["chunk_id"],
        ),
    )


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
