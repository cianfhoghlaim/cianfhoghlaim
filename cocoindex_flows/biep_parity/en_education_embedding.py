"""England Education Embedding — live CocoIndex 1.3.1 + LanceDB 0.42.1 App (replaces Wave 3 dummy stub)."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

app = build_bi_education_app(
    BIEducationFlowSpec(
        app_name="en_education_embedding",
        subnation_dir="england",
        subnation_slug="eng",
        phase="primary",
        language="en",
        description="England Education Embedding",
    )
)

__all__ = ["app"]
