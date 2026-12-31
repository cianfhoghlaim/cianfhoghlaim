"""Canonical UoG personal archive vertical pipeline bridge re-exporting 5-layer tertiary assets."""
from __future__ import annotations

import importlib

_l1 = importlib.import_module("orchestration.defs.1_ingestion.tertiary.uog_personal_archive_assets")
_l2 = importlib.import_module("orchestration.defs.2_materials.tertiary.uog_personal_archive_materials")
_l3 = importlib.import_module("orchestration.defs.3_model_lifecycle.tertiary.uog_personal_archive_lifecycle")

uog_personal_archive_stage0_audit = _l1.uog_personal_archive_stage0_audit
uog_personal_archive_stage1_collect = _l1.uog_personal_archive_stage1_collect
uog_personal_archive_duckdb_sink = _l1.uog_personal_archive_duckdb_sink
uog_personal_archive_structured_extract = _l2.uog_personal_archive_structured_extract
uog_personal_archive_typed_join = _l2.uog_personal_archive_typed_join
uog_personal_archive_embed_lance = _l3.uog_personal_archive_embed_lance

__all__ = [
    "uog_personal_archive_structured_extract",
    "uog_personal_archive_duckdb_sink",
    "uog_personal_archive_embed_lance",
    "uog_personal_archive_stage0_audit",
    "uog_personal_archive_stage1_collect",
    "uog_personal_archive_typed_join",
]
