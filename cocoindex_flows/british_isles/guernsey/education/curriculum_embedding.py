"""Bailiwick of Guernsey Curriculum — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="gg_education_embedding",
    subnation_dir="guernsey",
    subnation_slug="gg",
    phase="primary",
    language="en",
    description="Bailiwick of Guernsey Curriculum",
)
app = build_bi_education_app(SPEC)
gg_education_embedding = app

__all__ = ["SPEC", "app", "gg_education_embedding"]
