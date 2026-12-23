"""Personal Injuries Resolution Board (PIAB / Injuries.ie) — CocoIndex 1.4 App."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)

from ._factory import build_ie_law_app

PIAB_DUCKLAKE_TABLES: dict[str, str] = {
    "piab_pages": "cianfhoghlaim.law.ie.piab_pages",
    "piab_forms": "cianfhoghlaim.law.ie.piab_forms",
}

PIABEmbedding, PIABChunk, search_piab = build_ie_law_app(
    app_name="PIABEmbedding",
    chunk_class_name="PIABChunk",
    lance_table_name="cianfhoghlaim.law.ie.piab_chunks",
    ducklake_tables=PIAB_DUCKLAKE_TABLES,
    default_source="piab",
)
app = PIABEmbedding

__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBEDDER",
    "LANCE_DB",
    "PIAB_DUCKLAKE_TABLES",
    "PIABChunk",
    "PIABEmbedding",
    "app",
    "search_piab",
    "shared_lifespan",
]
