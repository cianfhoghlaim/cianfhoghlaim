"""Northern Ireland Education Embedding — live CocoIndex 1.3.1 + LanceDB 0.42.1 App (replaces Wave 3 dummy stub)."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

app = build_bi_education_app(
    BIEducationFlowSpec(
        app_name="ni_education_embedding",
        subnation_dir="northern_ireland",
        subnation_slug="ni",
        phase="primary",
        language="en",
        description="Northern Ireland Education Embedding",
    )
)

__all__ = ["app"]
