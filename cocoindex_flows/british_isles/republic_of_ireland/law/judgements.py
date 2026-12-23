"""Courts Service of Ireland Judgements — CocoIndex 1.4 App."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)

from ._factory import build_ie_law_app

JUDGEMENTS_DUCKLAKE_TABLES: dict[str, str] = {
    "judgements": "cianfhoghlaim.law.ie.judgements",
}

JudgementsEmbedding, JudgementsChunk, search_judgements = build_ie_law_app(
    app_name="JudgementsEmbedding",
    chunk_class_name="JudgementsChunk",
    lance_table_name="cianfhoghlaim.law.ie.judgements_chunks",
    ducklake_tables=JUDGEMENTS_DUCKLAKE_TABLES,
    default_source="judgements",
)
app = JudgementsEmbedding

__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBEDDER",
    "JUDGEMENTS_DUCKLAKE_TABLES",
    "LANCE_DB",
    "JudgementsChunk",
    "JudgementsEmbedding",
    "app",
    "search_judgements",
    "shared_lifespan",
]
