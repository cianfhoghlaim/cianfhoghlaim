"""ROI NCCA Primary Framework (EN/GA) — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="ie_primary_education_embedding",
    subnation_dir="republic_of_ireland",
    subnation_slug="ie",
    phase="primary",
    language="en",
    description="ROI NCCA Primary Framework (EN/GA)",
)
app = build_bi_education_app(SPEC)
ie_primary_education_embedding = app

__all__ = ["SPEC", "app", "ie_primary_education_embedding"]
