"""Bonneagar CocoIndex 1.4 Apps backed by `FlowSpec` (infra/stack docs & configs)."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import (
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows._shared.unified_factory import FlowSpec, build_corpus_app

BONNEAGAR_FLOW_SPECS: dict[str, FlowSpec] = {
    "infra_catalog": FlowSpec(
        app_name="bonneagar_infra_catalog_embedding",
        table_name="cianfhoghlaim.bonneagar.infra_catalog_chunks",
        source_dir="bonneagar/stacks",
        ducklake_tables=("cianfhoghlaim.bonneagar.infra_catalog",),
        included_patterns=("**/*.md", "**/blueprint.yaml", "**/pangolin.yaml"),
        text_columns=("stack_name", "title", "description", "markdown_text", "config_summary"),
        jurisdiction="internal",
        subject="bonneagar_infra",
        language="en",
        doc_kind="infra_catalog",
        sensitivity_tier="internal",
        schema_version="v2",
        enable_provenance_diff=True,
    ),
    "workflows": FlowSpec(
        app_name="bonneagar_workflows_embedding",
        table_name="cianfhoghlaim.bonneagar.workflows_chunks",
        ducklake_tables=("cianfhoghlaim.bonneagar.interactive_workflows",),
        text_columns=("workflow_name", "title", "description", "markdown_text", "content_text"),
        jurisdiction="internal",
        subject="bonneagar_workflows",
        language="en",
        doc_kind="workflow_doc",
        sensitivity_tier="internal",
        schema_version="v2",
        enable_provenance_diff=True,
    ),
}

infra_catalog_app = build_corpus_app(BONNEAGAR_FLOW_SPECS["infra_catalog"])
workflows_app = build_corpus_app(BONNEAGAR_FLOW_SPECS["workflows"])

__all__ = [
    "BONNEAGAR_FLOW_SPECS",
    "EMBEDDER",
    "LANCE_DB",
    "infra_catalog_app",
    "shared_lifespan",
    "workflows_app",
]
