"""Ireland Primary, Junior Cycle & Leaving Certificate phase CocoIndex 1.4 Apps."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import shared_lifespan
from cocoindex_flows.british_isles._education_factory import (
    BIEducationFlowSpec,
    build_bi_education_app,
)

SPEC = BIEducationFlowSpec(
    app_name="ie_primary_embedding",
    subnation_dir="republic_of_ireland",
    subnation_slug="ie",
    phase="primary",
    language="en",
    description="Ireland NCCA Primary Curriculum",
)
app = build_bi_education_app(SPEC)
ie_primary_embedding = app

__all__ = ["SPEC", "app", "ie_primary_embedding", "shared_lifespan"]
