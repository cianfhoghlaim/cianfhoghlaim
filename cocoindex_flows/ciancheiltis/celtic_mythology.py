"""Celtic Mythology & Folklore — CocoIndex 1.4 App.

Replaces the legacy Wave 3 stub in `celtic/mythology_embedding.py` with a complete
R1-R4 CocoIndex 1.4 pipeline reading Irish (Tuatha Dé Danann, Fianna, Ulster Cycle),
Welsh (Mabinogion), and Scottish Gaelic folklore rows from DuckLake and mounting
`cianfhoghlaim.heritage.celtic_mythology_chunks` with vector + BM25 FTS indices.
"""

from __future__ import annotations

import hashlib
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
from .._shared.cocoindex_query_api import async_hybrid_search_lance_table
from .._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

LANCEDB_TABLE = "cianfhoghlaim.heritage.celtic_mythology_chunks"
MYTHOLOGY_DUCKLAKE_TABLES: tuple[str, ...] = (
    "cianfhoghlaim.celtic.mythology.stories",
    "cianfhoghlaim.cultural_heritage.celtic_mythology",
    "cultural_heritage.celtic_mythology",
)


@dataclass
class CelticMythologyChunk:
    """One embedded Celtic mythology / folklore narrative chunk."""

    __coco_memo_type_id__ = "cianfhoghlaim.cultural_heritage.CelticMythologyChunk/v1"

    chunk_id: str
    story_id: str
    tradition: str  # "irish" | "welsh" | "scottish_gaelic" | "manx" | "breton" | "cornish"
    cycle: str  # "mythological" | "ulster" | "fenian" | "kings" | "mabinogi"
    language: str
    title: str
    entities_mentioned: str
    text: str
    source_url: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_mythology_row(
        row: dict[str, Any],
        target: Any | None = None,
    ) -> CelticMythologyChunk | None:
        title = str(row.get("title") or row.get("story_title") or "")
        body = str(
            row.get("text")
            or row.get("narrative_text")
            or row.get("summary")
            or row.get("description")
            or ""
        ).strip()
        if not title and not body:
            return None
        story_id = str(
            row.get("story_id")
            or row.get("id")
            or hashlib.sha256(f"{title}:{body[:64]}".encode()).hexdigest()[:16]
        )
        tradition = str(row.get("tradition") or "irish")
        cycle = str(row.get("cycle") or "mythological")
        lang = str(row.get("language") or "ga")
        entities = row.get("entities_mentioned") or row.get("deities") or ""
        entities_str = (
            ", ".join(str(x) for x in entities) if isinstance(entities, list) else str(entities)
        )
        embed_text = " | ".join(p for p in (title, cycle, entities_str, body) if p)
        vec = await coco.use_context(EMBEDDER).embed(embed_text, prompt_name="Document")
        chunk = CelticMythologyChunk(
            chunk_id=f"mythology:{tradition}:{story_id}",
            story_id=story_id,
            tradition=tradition,
            cycle=cycle,
            language=lang,
            title=title,
            entities_mentioned=entities_str,
            text=body or title,
            source_url=str(row.get("source_url") or ""),
            embedding=vec,
        )
        if target is not None:
            target.declare_row(row=chunk)
        return chunk

    @coco.fn
    async def app_main() -> None:
        target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE,
            table_schema=await coco_lancedb.TableSchema.from_class(
                CelticMythologyChunk,
                primary_key=["chunk_id"],
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")

        for row in read_ducklake_rows(MYTHOLOGY_DUCKLAKE_TABLES):
            await process_mythology_row(row, target)

    MythologyEmbedding = coco.App(
        coco.AppConfig(name="MythologyEmbedding"),
        app_main,
    )
    app = MythologyEmbedding
    _v1_conformance_app = MythologyEmbedding
else:  # pragma: no cover
    MythologyEmbedding = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]
    _v1_conformance_app = None  # type: ignore[assignment]


async def search_celtic_mythology(query: str, *, limit: int = 10) -> list[dict[str, Any]]:
    """Search Celtic mythology chunks via hybrid vector + BM25 RRF."""
    return await async_hybrid_search_lance_table(LANCEDB_TABLE, query, top_k=limit)


__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "MYTHOLOGY_DUCKLAKE_TABLES",
    "CelticMythologyChunk",
    "MythologyEmbedding",
    "_v1_conformance_app",
    "app",
    "search_celtic_mythology",
    "shared_lifespan",
]
