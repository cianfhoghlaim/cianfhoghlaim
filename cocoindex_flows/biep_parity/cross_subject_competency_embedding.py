"""British Isles Cross-Subject Competency Embedding — live CocoIndex 1.3.1 + LanceDB 0.42.1 App (replaces Wave 3 dummy stub)."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

app = build_bi_education_app(
    BIEducationFlowSpec(
        app_name="cross_subject_competency_embedding",
        subnation_dir="republic_of_ireland",
        subnation_slug="ie",
        phase="primary",
        language="en",
        description="British Isles Cross-Subject Competency Embedding",
    )
)

__all__ = ["app"]
