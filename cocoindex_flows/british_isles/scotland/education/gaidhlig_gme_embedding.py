"""Scotland Foghlam tro Mheadhan na Gàidhlig (GME) & SQA Gàidhlig — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="sct_gaidhlig_gme_embedding",
    subnation_dir="scotland",
    subnation_slug="sct",
    phase="primary",
    language="gd",
    description="Scotland Foghlam tro Mheadhan na Gàidhlig (GME) & SQA Gàidhlig",
)
app = build_bi_education_app(SPEC)
sct_gaidhlig_gme_embedding = app

__all__ = ["SPEC", "app", "sct_gaidhlig_gme_embedding"]
