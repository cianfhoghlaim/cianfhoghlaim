"""Crypteolas CocoIndex 1.4 Apps backed by `FlowSpec` (chain, defi, protocol docs)."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import (
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows._shared.unified_factory import FlowSpec, build_corpus_app

CRYPTEOLAS_FLOW_SPECS: dict[str, FlowSpec] = {
    "chain": FlowSpec(
        app_name="crypteolas_chain_embedding",
        table_name="cianfhoghlaim.crypteolas.chain_chunks",
        ducklake_tables=(
            "cianfhoghlaim.crypteolas.chain_events",
            "cianfhoghlaim.crypteolas.chain_repos",
        ),
        text_columns=("title", "description", "markdown_text", "content_text", "summary"),
        jurisdiction="global",
        subject="crypteolas_chain",
        language="en",
        doc_kind="blockchain",
        sensitivity_tier="public",
        schema_version="v2",
        enable_provenance_diff=True,
    ),
    "defi": FlowSpec(
        app_name="crypteolas_defi_embedding",
        table_name="cianfhoghlaim.crypteolas.defi_chunks",
        ducklake_tables=(
            "cianfhoghlaim.crypteolas.defi_protocols",
            "cianfhoghlaim.crypteolas.defi_subgraphs",
            "cianfhoghlaim.crypteolas.defi_markets",
        ),
        text_columns=("protocol_name", "title", "description", "content_text", "markdown_text"),
        jurisdiction="global",
        subject="crypteolas_defi",
        language="en",
        doc_kind="defi",
        sensitivity_tier="public",
        schema_version="v2",
        enable_provenance_diff=True,
    ),
    "docs": FlowSpec(
        app_name="crypteolas_docs_embedding",
        table_name="cianfhoghlaim.crypteolas.docs_chunks",
        ducklake_tables=("cianfhoghlaim.crypteolas.protocol_docs",),
        text_columns=("title", "markdown_text", "content_text", "description", "text"),
        jurisdiction="global",
        subject="crypteolas_docs",
        language="en",
        doc_kind="documentation",
        sensitivity_tier="public",
        schema_version="v2",
        enable_provenance_diff=True,
    ),
}

chain_app = build_corpus_app(CRYPTEOLAS_FLOW_SPECS["chain"])
defi_app = build_corpus_app(CRYPTEOLAS_FLOW_SPECS["defi"])
docs_app = build_corpus_app(CRYPTEOLAS_FLOW_SPECS["docs"])

__all__ = [
    "CRYPTEOLAS_FLOW_SPECS",
    "EMBEDDER",
    "LANCE_DB",
    "chain_app",
    "defi_app",
    "docs_app",
    "shared_lifespan",
]
