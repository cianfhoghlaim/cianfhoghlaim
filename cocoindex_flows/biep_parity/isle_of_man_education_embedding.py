"""Isle of Man Education Embedding — live CocoIndex 1.3.1 + LanceDB 0.42.1 App (replaces Wave 3 dummy stub)."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

app = build_bi_education_app(
    BIEducationFlowSpec(
        app_name="isle_of_man_education_embedding",
        subnation_dir="isle_of_man",
        subnation_slug="im",
        phase="primary",
        language="en",
        description="Isle of Man Education Embedding",
    )
)

__all__ = ["app"]
