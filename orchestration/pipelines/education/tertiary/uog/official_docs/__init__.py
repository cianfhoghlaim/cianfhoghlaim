"""Canonical UoG official documents vertical pipeline bridge re-exporting 5-layer tertiary assets."""
from __future__ import annotations

import importlib

_l1 = importlib.import_module("orchestration.defs.1_ingestion.tertiary.uog_official_docs_assets")
_l2 = importlib.import_module("orchestration.defs.2_materials.tertiary.uog_official_docs_materials")
_l3 = importlib.import_module("orchestration.defs.3_model_lifecycle.tertiary.uog_official_docs_lifecycle")

uog_official_docs_stage0_audit = _l1.uog_official_docs_stage0_audit
uog_official_docs_stage1_collect = _l1.uog_official_docs_stage1_collect
uog_official_docs_duckdb_sink = _l1.uog_official_docs_duckdb_sink
uog_official_docs_structured_extract = _l2.uog_official_docs_structured_extract
uog_official_docs_embed_lance = _l3.uog_official_docs_embed_lance

__all__ = [
    "uog_official_docs_structured_extract",
    "uog_official_docs_duckdb_sink",
    "uog_official_docs_embed_lance",
    "uog_official_docs_stage0_audit",
    "uog_official_docs_stage1_collect",
]
