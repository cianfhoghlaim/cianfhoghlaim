"""Jersey Curriculum — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="je_education_embedding",
    subnation_dir="jersey",
    subnation_slug="je",
    phase="primary",
    language="en",
    description="Jersey Curriculum",
)
app = build_bi_education_app(SPEC)
je_education_embedding = app

__all__ = ["SPEC", "app", "je_education_embedding"]
