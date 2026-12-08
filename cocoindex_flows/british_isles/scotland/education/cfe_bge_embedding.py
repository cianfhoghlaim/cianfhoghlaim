"""Scotland Education Scotland CfE Early-Fourth Level (P1-S3) — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="sct_cfe_bge_embedding",
    subnation_dir="scotland",
    subnation_slug="sct",
    phase="primary",
    language="en",
    description="Scotland Education Scotland CfE Early-Fourth Level (P1-S3)",
)
app = build_bi_education_app(SPEC)
sct_cfe_bge_embedding = app

__all__ = ["SPEC", "app", "sct_cfe_bge_embedding"]
