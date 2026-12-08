"""Isle of Man DESC Curriculum — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="im_education_embedding",
    subnation_dir="isle_of_man",
    subnation_slug="im",
    phase="primary",
    language="en",
    description="Isle of Man DESC Curriculum",
)
app = build_bi_education_app(SPEC)
im_education_embedding = app

__all__ = ["SPEC", "app", "im_education_embedding"]
