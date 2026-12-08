"""England GCSE & GCE A-Level (AQA, OCR, Pearson Edexcel) — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="eng_gcse_alevel_embedding",
    subnation_dir="england",
    subnation_slug="eng",
    phase="upper_secondary",
    language="en",
    description="England GCSE & GCE A-Level (AQA, OCR, Pearson Edexcel)",
)
app = build_bi_education_app(SPEC)
eng_gcse_alevel_embedding = app

__all__ = ["SPEC", "app", "eng_gcse_alevel_embedding"]
