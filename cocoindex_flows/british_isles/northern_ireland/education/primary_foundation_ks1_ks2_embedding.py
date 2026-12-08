"""Northern Ireland CCEA Foundation, KS1 & KS2 Primary — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="ni_primary_education_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="primary",
    language="en",
    description="Northern Ireland CCEA Foundation, KS1 & KS2 Primary",
)
app = build_bi_education_app(SPEC)
ni_primary_education_embedding = app

__all__ = ["SPEC", "app", "ni_primary_education_embedding"]
