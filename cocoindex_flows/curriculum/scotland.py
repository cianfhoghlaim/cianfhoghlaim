"""Scotland Curriculum for Excellence (BGE, SQA Senior Phase, Gàidhlig GME, Scots) — CocoIndex 1.4 Apps."""

from __future__ import annotations

from .._shared._lifespan import shared_lifespan
from ._factory import BIEducationFlowSpec, build_bi_education_app

CFE_BGE_SPEC = BIEducationFlowSpec(
    app_name="sct_cfe_bge_embedding",
    subnation_dir="scotland",
    subnation_slug="sct",
    phase="cfe_bge",
    language="en",
    description="Scotland Curriculum for Excellence Broad General Education (3-15)",
)
SQA_SENIOR_SPEC = BIEducationFlowSpec(
    app_name="sct_sqa_senior_phase_embedding",
    subnation_dir="scotland",
    subnation_slug="sct",
    phase="sqa_senior_phase",
    language="en",
    description="Scotland SQA Senior Phase (National 5, Higher, Advanced Higher)",
)
GAIDHLIG_GME_SPEC = BIEducationFlowSpec(
    app_name="sct_gaidhlig_gme_embedding",
    subnation_dir="scotland",
    subnation_slug="sct",
    phase="gaidhlig_gme",
    language="gd",
    description="Scotland Gaelic Medium Education (Foghlam tro Mheadhan na Gàidhlig)",
)
SCOTS_LANG_SPEC = BIEducationFlowSpec(
    app_name="sct_scots_language_embedding",
    subnation_dir="scotland",
    subnation_slug="sct",
    phase="scots_language",
    language="sco",
    description="Scotland Education Scotland Scots Language Award & CfE",
)

sct_cfe_bge_embedding = build_bi_education_app(CFE_BGE_SPEC)
sct_sqa_senior_phase_embedding = build_bi_education_app(SQA_SENIOR_SPEC)
sct_gaidhlig_gme_embedding = build_bi_education_app(GAIDHLIG_GME_SPEC)
sct_scots_language_embedding = build_bi_education_app(SCOTS_LANG_SPEC)
app = sct_cfe_bge_embedding

__all__ = [
    "CFE_BGE_SPEC",
    "GAIDHLIG_GME_SPEC",
    "SCOTS_LANG_SPEC",
    "SQA_SENIOR_SPEC",
    "app",
    "sct_cfe_bge_embedding",
    "sct_gaidhlig_gme_embedding",
    "sct_scots_language_embedding",
    "sct_sqa_senior_phase_embedding",
    "shared_lifespan",
]
