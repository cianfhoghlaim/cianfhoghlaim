"""Wales Curriculum for Wales (Cwricwlwm i Gymru) — CocoIndex 1.4 App."""

from __future__ import annotations

from .._shared._lifespan import shared_lifespan
from ._factory import BIEducationFlowSpec, build_bi_education_app

SPEC = BIEducationFlowSpec(
    app_name="wls_curriculum_embedding",
    subnation_dir="wales",
    subnation_slug="wls",
    phase="curriculum_for_wales",
    language="cy",
    description="Wales Hwb Curriculum for Wales (Cwricwlwm i Gymru)",
)
app = build_bi_education_app(SPEC)
wls_curriculum_embedding = app

__all__ = ["SPEC", "app", "shared_lifespan", "wls_curriculum_embedding"]
