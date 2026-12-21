"""Northern Ireland CCEA Primary, Post-Primary, Gaeloideachas & Ulster-Scots — CocoIndex 1.4 Apps."""

from __future__ import annotations

from .._shared._lifespan import shared_lifespan
from ._factory import BIEducationFlowSpec, build_bi_education_app

NI_PRIMARY_SPEC = BIEducationFlowSpec(
    app_name="ni_primary_foundation_ks1_ks2_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="primary_foundation_ks1_ks2",
    language="en",
    description="Northern Ireland CCEA Foundation Stage & Primary KS1-KS2",
)
NI_POST_PRIMARY_SPEC = BIEducationFlowSpec(
    app_name="ni_post_primary_ccea_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="post_primary_ccea",
    language="en",
    description="Northern Ireland CCEA KS3, GCSE & GCE Post-Primary",
)
NI_GAELOIDEACHAS_SPEC = BIEducationFlowSpec(
    app_name="ni_gaeloideachas_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="gaeloideachas",
    language="ga",
    description="Northern Ireland CCEA Irish-Medium Education (Gaeloideachas)",
)
NI_ULSTER_SCOTS_SPEC = BIEducationFlowSpec(
    app_name="ni_ulster_scots_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="ulster_scots",
    language="uls",
    description="Northern Ireland Ulster-Scots Agency & CCEA Curriculum Resources",
)

ni_primary_foundation_ks1_ks2_embedding = build_bi_education_app(NI_PRIMARY_SPEC)
ni_post_primary_ccea_embedding = build_bi_education_app(NI_POST_PRIMARY_SPEC)
ni_gaeloideachas_embedding = build_bi_education_app(NI_GAELOIDEACHAS_SPEC)
ni_ulster_scots_embedding = build_bi_education_app(NI_ULSTER_SCOTS_SPEC)
app = ni_primary_foundation_ks1_ks2_embedding

__all__ = [
    "NI_GAELOIDEACHAS_SPEC",
    "NI_POST_PRIMARY_SPEC",
    "NI_PRIMARY_SPEC",
    "NI_ULSTER_SCOTS_SPEC",
    "app",
    "ni_gaeloideachas_embedding",
    "ni_post_primary_ccea_embedding",
    "ni_primary_foundation_ks1_ks2_embedding",
    "ni_ulster_scots_embedding",
    "shared_lifespan",
]
