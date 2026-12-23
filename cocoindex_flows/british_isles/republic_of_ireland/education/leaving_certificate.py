"""Ireland Leaving Certificate General Corpus — CocoIndex 1.4 App."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import shared_lifespan
from cocoindex_flows.british_isles._education_factory import (
    BIEducationFlowSpec,
    build_bi_education_app,
)

SPEC = BIEducationFlowSpec(
    app_name="ie_leaving_certificate_embedding",
    subnation_dir="republic_of_ireland",
    subnation_slug="ie",
    phase="leaving_certificate",
    language="en",
    description="Ireland NCCA Leaving Certificate Senior Cycle",
    subdir_filter="leaving_certificate",
)
app = build_bi_education_app(SPEC)
ie_leaving_certificate_embedding = app

__all__ = ["SPEC", "app", "ie_leaving_certificate_embedding", "shared_lifespan"]
