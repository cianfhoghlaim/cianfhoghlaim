"""England DfE Secondary KS3 & UK NCCE Computing — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="eng_secondary_ks3_embedding",
    subnation_dir="england",
    subnation_slug="eng",
    phase="lower_secondary",
    language="en",
    description="England DfE Secondary KS3 & UK NCCE Computing",
)
app = build_bi_education_app(SPEC)
eng_secondary_ks3_embedding = app

__all__ = ["SPEC", "app", "eng_secondary_ks3_embedding"]
