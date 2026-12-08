"""ROI NCCA/SEC Leaving Certificate (EN/GA) — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="ie_leaving_certificate_embedding",
    subnation_dir="republic_of_ireland",
    subnation_slug="ie",
    phase="upper_secondary",
    language="en",
    description="ROI NCCA/SEC Leaving Certificate & Transition Year (EN/GA)",
    subdir_filter="leaving_certificate",
)
app = build_bi_education_app(SPEC)
ie_leaving_certificate_embedding = app

__all__ = ["SPEC", "app", "ie_leaving_certificate_embedding"]
