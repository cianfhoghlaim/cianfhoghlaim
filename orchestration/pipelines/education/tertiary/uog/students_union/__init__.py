"""Canonical UoG Students' Union vertical pipeline bridge re-exporting L1 tertiary assets."""
from __future__ import annotations

import importlib

_l1 = importlib.import_module("orchestration.defs.1_ingestion.tertiary.uog_students_union_assets")

uog_su_collect = _l1.uog_su_collect
uog_su_stage0_audit = _l1.uog_su_stage0_audit

__all__ = [
    "uog_su_collect",
    "uog_su_stage0_audit",
]
