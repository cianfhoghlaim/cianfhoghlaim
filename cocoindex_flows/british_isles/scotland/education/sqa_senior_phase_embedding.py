"""Scotland SQA National 3/4/5, Higher & Advanced Higher — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="sct_sqa_senior_phase_embedding",
    subnation_dir="scotland",
    subnation_slug="sct",
    phase="upper_secondary",
    language="en",
    description="Scotland SQA National 3/4/5, Higher & Advanced Higher",
)
app = build_bi_education_app(SPEC)
sct_sqa_senior_phase_embedding = app

__all__ = ["SPEC", "app", "sct_sqa_senior_phase_embedding"]
