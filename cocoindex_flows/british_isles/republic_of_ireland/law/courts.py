"""Courts Service of Ireland (Forms & Fees) — CocoIndex 1.4 App."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)

from ._factory import build_ie_law_app

COURTS_DUCKLAKE_TABLES: dict[str, str] = {
    "courts_forms": "cianfhoghlaim.law.ie.courts_forms",
    "court_fees": "cianfhoghlaim.law.ie.court_fees",
}

CourtsEmbedding, CourtsChunk, search_courts = build_ie_law_app(
    app_name="CourtsEmbedding",
    chunk_class_name="CourtsChunk",
    lance_table_name="cianfhoghlaim.law.ie.courts_chunks",
    ducklake_tables=COURTS_DUCKLAKE_TABLES,
    default_source="courts",
)
app = CourtsEmbedding

__all__ = [
    "COCOINDEX_AVAILABLE",
    "COURTS_DUCKLAKE_TABLES",
    "EMBEDDER",
    "LANCE_DB",
    "CourtsChunk",
    "CourtsEmbedding",
    "app",
    "search_courts",
    "shared_lifespan",
]
