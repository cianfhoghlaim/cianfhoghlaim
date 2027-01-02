"""Northern Ireland CCEA (KS3, GCSE, GCE A-Level, DENI Circulars & Irish-Medium Education) — CocoIndex 1.4 Apps."""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import shared_lifespan
from cocoindex_flows.british_isles._education_factory import (
    BIEducationFlowSpec,
    build_bi_education_app,
)

NI_KS3_SPEC = BIEducationFlowSpec(
    app_name="ni_ks3_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="ks3",
    language="en",
    subdir_filter="ks3",
    description="Northern Ireland CCEA Statutory Key Stage 3 Curriculum",
)

NI_CCEA_GCSE_SPEC = BIEducationFlowSpec(
    app_name="ni_ccea_gcse_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="gcse",
    language="en",
    subdir_filter="gcse",
    description="Northern Ireland CCEA GCSE Specifications, Past Papers & Mark Schemes",
)

NI_CCEA_ALEVEL_SPEC = BIEducationFlowSpec(
    app_name="ni_ccea_alevel_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="a_level",
    language="en",
    subdir_filter="a_level",
    description="Northern Ireland CCEA GCE AS & A-Level Specifications, Past Papers & Mark Schemes",
)

NI_DENI_POLICY_SPEC = BIEducationFlowSpec(
    app_name="ni_deni_policy_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="deni_circulars",
    language="en",
    subdir_filter="deni_circulars",
    description="Department of Education Northern Ireland (DENI) & CCEA Policy Circulars",
)

NI_GAEILGE_IME_SPEC = BIEducationFlowSpec(
    app_name="ni_gaeilge_ime_embedding",
    subnation_dir="northern_ireland",
    subnation_slug="ni",
    phase="irish_medium",
    language="ga",
    description="Northern Ireland Irish-Medium Education (Gaeloideachas) & CCEA Gaeilge",
)

ni_ks3_embedding = build_bi_education_app(NI_KS3_SPEC)
ni_ccea_gcse_embedding = build_bi_education_app(NI_CCEA_GCSE_SPEC)
ni_ccea_alevel_embedding = build_bi_education_app(NI_CCEA_ALEVEL_SPEC)
ni_deni_policy_embedding = build_bi_education_app(NI_DENI_POLICY_SPEC)
ni_gaeilge_ime_embedding = build_bi_education_app(NI_GAEILGE_IME_SPEC)

app = ni_ccea_gcse_embedding

ALL_NI_EDUCATION_APPS = (
    ni_ks3_embedding,
    ni_ccea_gcse_embedding,
    ni_ccea_alevel_embedding,
    ni_deni_policy_embedding,
    ni_gaeilge_ime_embedding,
)

__all__ = [
    "ALL_NI_EDUCATION_APPS",
    "NI_CCEA_ALEVEL_SPEC",
    "NI_CCEA_GCSE_SPEC",
    "NI_DENI_POLICY_SPEC",
    "NI_GAEILGE_IME_SPEC",
    "NI_KS3_SPEC",
    "app",
    "ni_ccea_alevel_embedding",
    "ni_ccea_gcse_embedding",
    "ni_deni_policy_embedding",
    "ni_gaeilge_ime_embedding",
    "ni_ks3_embedding",
    "shared_lifespan",
]
