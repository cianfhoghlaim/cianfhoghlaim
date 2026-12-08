"""ROI NCCA/SEC Junior Cycle (EN/GA) — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="ie_junior_cycle_embedding",
    subnation_dir="republic_of_ireland",
    subnation_slug="ie",
    phase="lower_secondary",
    language="en",
    description="ROI NCCA/SEC Junior Cycle (EN/GA)",
    subdir_filter="junior_cycle",
)
app = build_bi_education_app(SPEC)
ie_junior_cycle_embedding = app

__all__ = ["SPEC", "app", "ie_junior_cycle_embedding"]
