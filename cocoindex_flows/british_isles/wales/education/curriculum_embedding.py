"""Wales Curriculum for Wales & WJEC — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="wls_education_embedding",
    subnation_dir="wales",
    subnation_slug="wls",
    phase="primary",
    language="en",
    description="Wales Curriculum for Wales & WJEC",
)
app = build_bi_education_app(SPEC)
wls_education_embedding = app

__all__ = ["SPEC", "app", "wls_education_embedding"]
