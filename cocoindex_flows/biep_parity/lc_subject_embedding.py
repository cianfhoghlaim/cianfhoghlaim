"""Ireland Leaving Certificate Subject Embedding — live CocoIndex 1.3.1 + LanceDB 0.42.1 App (replaces Wave 3 dummy stub)."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

app = build_bi_education_app(
    BIEducationFlowSpec(
        app_name="lc_subject_embedding",
        subnation_dir="republic_of_ireland",
        subnation_slug="ie",
        phase="upper_secondary",
        language="en",
        description="Ireland Leaving Certificate Subject Embedding",
    )
)

__all__ = ["app"]
