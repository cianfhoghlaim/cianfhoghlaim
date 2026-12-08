"""Northern Ireland CCEA / Ulster-Scots Agency Curriculum — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="ni_ulster_scots_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="primary",
    language="uls",
    description="Northern Ireland CCEA / Ulster-Scots Agency Curriculum",
)
app = build_bi_education_app(SPEC)
ni_ulster_scots_embedding = app

__all__ = ["SPEC", "app", "ni_ulster_scots_embedding"]
