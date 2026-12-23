"""England DfE EYFS & Primary KS1-KS2 National Curriculum — CocoIndex 1.4 App."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import shared_lifespan
from cocoindex_flows.british_isles._education_factory import (
    BIEducationFlowSpec,
    build_bi_education_app,
)

SPEC = BIEducationFlowSpec(
    app_name="eng_primary_ks1_ks2_embedding",
    subnation_dir="england",
    subnation_slug="eng",
    phase="primary",
    language="en",
    description="England DfE EYFS & Primary KS1-KS2 National Curriculum",
)
app = build_bi_education_app(SPEC)
eng_primary_ks1_ks2_embedding = app

__all__ = ["SPEC", "app", "eng_primary_ks1_ks2_embedding", "shared_lifespan"]
