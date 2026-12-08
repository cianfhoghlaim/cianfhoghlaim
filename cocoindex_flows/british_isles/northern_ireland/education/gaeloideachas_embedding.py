"""Northern Ireland Comhairle na Gaelscolaíochta / CCEA Irish-Medium — CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 App."""
from __future__ import annotations

from cocoindex_flows.british_isles._education_factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="ni_gaeloideachas_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="primary",
    language="ga",
    description="Northern Ireland Comhairle na Gaelscolaíochta / CCEA Irish-Medium",
)
app = build_bi_education_app(SPEC)
ni_gaeloideachas_embedding = app

__all__ = ["SPEC", "app", "ni_gaeloideachas_embedding"]
