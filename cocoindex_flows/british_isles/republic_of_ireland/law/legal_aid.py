"""Legal Aid Board of Ireland — CocoIndex 1.4 App."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)

from ._factory import build_ie_law_app

LEGAL_AID_DUCKLAKE_TABLES: dict[str, str] = {
    "legal_aid_centres": "cianfhoghlaim.law.ie.legal_aid_centres",
    "legal_aid_eligibility": "cianfhoghlaim.law.ie.legal_aid_eligibility",
}

LegalAidEmbedding, LegalAidChunk, search_legal_aid = build_ie_law_app(
    app_name="LegalAidEmbedding",
    chunk_class_name="LegalAidChunk",
    lance_table_name="cianfhoghlaim.law.ie.legal_aid_chunks",
    ducklake_tables=LEGAL_AID_DUCKLAKE_TABLES,
    default_source="legal_aid",
)
app = LegalAidEmbedding

__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBEDDER",
    "LANCE_DB",
    "LEGAL_AID_DUCKLAKE_TABLES",
    "LegalAidChunk",
    "LegalAidEmbedding",
    "app",
    "search_legal_aid",
    "shared_lifespan",
]
