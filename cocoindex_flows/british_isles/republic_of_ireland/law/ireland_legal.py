"""Ireland Unified Legal & Civic Pipeline — CocoIndex 1.4 App."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)

from ._factory import build_ie_law_app

IRELAND_LEGAL_DUCKLAKE_TABLES: dict[str, str] = {
    "piab_pages": "cianfhoghlaim.law.ie.piab_pages",
    "piab_forms": "cianfhoghlaim.law.ie.piab_forms",
    "courts_forms": "cianfhoghlaim.law.ie.courts_forms",
    "judgements": "cianfhoghlaim.law.ie.judgements",
    "court_fees": "cianfhoghlaim.law.ie.court_fees",
    "court_rules": "cianfhoghlaim.law.ie.court_rules",
    "wrc_pages": "cianfhoghlaim.law.ie.wrc_pages",
    "wrc_decisions": "cianfhoghlaim.law.ie.wrc_decisions",
    "citizensinfo": "cianfhoghlaim.law.ie.citizensinfo_articles",
    "gov_ie": "cianfhoghlaim.law.ie.gov_ie_pages",
    "statute_links": "cianfhoghlaim.law.ie.statute_links",
}

IrelandLegalEmbedding, IrelandLegalChunk, search_ireland_legal = build_ie_law_app(
    app_name="IrelandLegalEmbedding",
    chunk_class_name="IrelandLegalChunk",
    lance_table_name="ireland_legal_chunks",
    ducklake_tables=IRELAND_LEGAL_DUCKLAKE_TABLES,
    default_source="ireland_legal",
)
app = IrelandLegalEmbedding

__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBEDDER",
    "IRELAND_LEGAL_DUCKLAKE_TABLES",
    "LANCE_DB",
    "IrelandLegalChunk",
    "IrelandLegalEmbedding",
    "app",
    "search_ireland_legal",
    "shared_lifespan",
]
