"""England GCSE & A-Level General Corpus — CocoIndex 1.4 App."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import shared_lifespan
from cocoindex_flows.british_isles._education_factory import (
    BIEducationFlowSpec,
    build_bi_education_app,
)

SPEC = BIEducationFlowSpec(
    app_name="eng_gcse_alevel_embedding",
    subnation_dir="england",
    subnation_slug="eng",
    phase="gcse_alevel",
    language="en",
    description="England Ofqual / DfE GCSE & A-Level Specifications",
)
app = build_bi_education_app(SPEC)
eng_gcse_alevel_embedding = app

__all__ = ["SPEC", "app", "eng_gcse_alevel_embedding", "shared_lifespan"]
