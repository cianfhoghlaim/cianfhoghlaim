"""Canonical UoG exam papers vertical pipeline bridge re-exporting 5-layer tertiary assets."""
from __future__ import annotations

import importlib

_mod = importlib.import_module("orchestration.defs.1_ingestion.tertiary.uog_exam_assets")

GROUP_NAME = _mod.GROUP_NAME
build_uog_exam_definitions = _mod.build_uog_exam_definitions
uog_exam_assets = _mod.uog_exam_assets
uog_exam_login_health = _mod.uog_exam_login_health
uog_exam_los_map = _mod.uog_exam_los_map
uog_exam_module_discovery = _mod.uog_exam_module_discovery
uog_exam_papers_download = _mod.uog_exam_papers_download
uog_exam_papers_nightly = _mod.uog_exam_papers_nightly
uog_exam_papers_ocr_extract = _mod.uog_exam_papers_ocr_extract

__all__ = [
    "GROUP_NAME",
    "build_uog_exam_definitions",
    "uog_exam_assets",
    "uog_exam_login_health",
    "uog_exam_los_map",
    "uog_exam_module_discovery",
    "uog_exam_papers_download",
    "uog_exam_papers_nightly",
    "uog_exam_papers_ocr_extract",
]
