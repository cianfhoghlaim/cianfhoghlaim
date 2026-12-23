"""HMGCC rolling-window CocoIndex 1.4 App backed by `FlowSpec`."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import (
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows._shared.unified_factory import FlowSpec, build_corpus_app

HMGCC_FLOW_SPEC = FlowSpec(
    app_name="british_isles_hmgcc_embedding",
    table_name="cianfhoghlaim.british_isles.hmgcc_chunks",
    ducklake_tables=("cianfhoghlaim.british_isles.hmgcc_rolling_window",),
    text_columns=("title", "summary", "description", "markdown_text", "content_text"),
    jurisdiction="uk",
    subject="hmgcc",
    language="en",
    doc_kind="research_bulletin",
    sensitivity_tier="internal",
    schema_version="v2",
    enable_provenance_diff=True,
)

hmgcc_app = build_corpus_app(HMGCC_FLOW_SPEC)

__all__ = [
    "EMBEDDER",
    "HMGCC_FLOW_SPEC",
    "LANCE_DB",
    "hmgcc_app",
    "shared_lifespan",
]
