"""Canonical 8-subnation `<iso>_education_pipeline` registry for British Isles Education (`cianfhoghlaim`)."""
from __future__ import annotations

from dlt_sources.british_isles._cross.jurisdiction_pipeline_base import JurisdictionPipelineBase
from dlt_sources.british_isles.crown_dependencies.guernsey.education.guernsey_jurisdiction_pipeline import (
    guernsey_jurisdiction_pipeline as gg_education_pipeline,
)
from dlt_sources.british_isles.crown_dependencies.isle_of_man.education.isle_of_man_jurisdiction_pipeline import (
    isle_of_man_jurisdiction_pipeline as im_education_pipeline,
)
from dlt_sources.british_isles.crown_dependencies.jersey.education.jersey_jurisdiction_pipeline import (
    jersey_jurisdiction_pipeline as je_education_pipeline,
)
from dlt_sources.british_isles.republic_of_ireland.education.ireland_jurisdiction_pipeline import (
    ie_education_pipeline,
)
from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.england.education.england_jurisdiction_pipeline import (
    england_jurisdiction_pipeline as eng_education_pipeline,
)
from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.northern_ireland.education.northern_ireland_jurisdiction_pipeline import (
    northern_ireland_jurisdiction_pipeline as ni_education_pipeline,
)
from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.scotland.education.scotland_jurisdiction_pipeline import (
    scotland_jurisdiction_pipeline as sct_education_pipeline,
)
from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.wales.education.wales_jurisdiction_pipeline import (
    wales_jurisdiction_pipeline as wls_education_pipeline,
)

BI_EDUCATION_PIPELINES: dict[str, JurisdictionPipelineBase] = {
    "ie": ie_education_pipeline,
    "eng": eng_education_pipeline,
    "ni": ni_education_pipeline,
    "sct": sct_education_pipeline,
    "wls": wls_education_pipeline,
    "im": im_education_pipeline,
    "je": je_education_pipeline,
    "gg": gg_education_pipeline,
}

__all__ = [
    "BI_EDUCATION_PIPELINES",
    "eng_education_pipeline",
    "gg_education_pipeline",
    "ie_education_pipeline",
    "im_education_pipeline",
    "je_education_pipeline",
    "ni_education_pipeline",
    "sct_education_pipeline",
    "wls_education_pipeline",
]
