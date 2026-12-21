"""Crown Dependencies (Isle of Man, Jersey, Guernsey) Education — CocoIndex 1.4 Apps."""

from __future__ import annotations

from .._shared._lifespan import shared_lifespan
from ._factory import BIEducationFlowSpec, build_bi_education_app

IOM_SPEC = BIEducationFlowSpec(
    app_name="im_curriculum_embedding",
    subnation_dir="isle_of_man",
    subnation_slug="im",
    phase="curriculum",
    language="en",
    description="Isle of Man DESC Essentials for Learning Curriculum",
)
JERSEY_SPEC = BIEducationFlowSpec(
    app_name="je_curriculum_embedding",
    subnation_dir="jersey",
    subnation_slug="je",
    phase="curriculum",
    language="en",
    description="Jersey CYPES Jersey Curriculum",
)
GUERNSEY_SPEC = BIEducationFlowSpec(
    app_name="gg_curriculum_embedding",
    subnation_dir="guernsey",
    subnation_slug="gg",
    phase="curriculum",
    language="en",
    description="Guernsey Bailiwick of Guernsey Curriculum",
)

im_curriculum_embedding = build_bi_education_app(IOM_SPEC)
je_curriculum_embedding = build_bi_education_app(JERSEY_SPEC)
gg_curriculum_embedding = build_bi_education_app(GUERNSEY_SPEC)
app = im_curriculum_embedding

__all__ = [
    "GUERNSEY_SPEC",
    "IOM_SPEC",
    "JERSEY_SPEC",
    "app",
    "gg_curriculum_embedding",
    "im_curriculum_embedding",
    "je_curriculum_embedding",
    "shared_lifespan",
]
