"""Northern Ireland CCEA KS3, GCSE & GCE A-Level — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="ni_post_primary_ccea_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="upper_secondary",
    language="en",
    description="Northern Ireland CCEA KS3, GCSE & GCE A-Level",
)
app = build_bi_education_app(SPEC)
ni_post_primary_ccea_embedding = app

__all__ = ["SPEC", "app", "ni_post_primary_ccea_embedding"]
