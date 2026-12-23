"""England DfE Secondary KS3 National Curriculum — CocoIndex 1.4 App."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import shared_lifespan
from cocoindex_flows.british_isles._education_factory import (
    BIEducationFlowSpec,
    build_bi_education_app,
)

SPEC = BIEducationFlowSpec(
    app_name="eng_secondary_ks3_embedding",
    subnation_dir="england",
    subnation_slug="eng",
    phase="secondary_ks3",
    language="en",
    description="England DfE Secondary KS3 National Curriculum",
)
app = build_bi_education_app(SPEC)
eng_secondary_ks3_embedding = app

__all__ = ["SPEC", "app", "eng_secondary_ks3_embedding", "shared_lifespan"]
