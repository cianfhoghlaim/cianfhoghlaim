"""Superior, Circuit & District Court Rules of Ireland — CocoIndex 1.4 App."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)

from ._factory import build_ie_law_app

COURT_RULES_DUCKLAKE_TABLES: dict[str, str] = {
    "court_rules": "cianfhoghlaim.law.ie.court_rules",
}

CourtRulesEmbedding, CourtRulesChunk, search_court_rules = build_ie_law_app(
    app_name="CourtRulesEmbedding",
    chunk_class_name="CourtRulesChunk",
    lance_table_name="cianfhoghlaim.law.ie.court_rules_chunks",
    ducklake_tables=COURT_RULES_DUCKLAKE_TABLES,
    default_source="court_rules",
)
app = CourtRulesEmbedding

__all__ = [
    "COCOINDEX_AVAILABLE",
    "COURT_RULES_DUCKLAKE_TABLES",
    "EMBEDDER",
    "LANCE_DB",
    "CourtRulesChunk",
    "CourtRulesEmbedding",
    "app",
    "search_court_rules",
    "shared_lifespan",
]
