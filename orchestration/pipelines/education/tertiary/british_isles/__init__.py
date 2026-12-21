"""Canonical British Isles tertiary HEI vertical pipeline bridge re-exporting L1-L2 tertiary assets."""
from __future__ import annotations

import importlib

_l1 = importlib.import_module("orchestration.defs.1_ingestion.tertiary.british_isles_tertiary_assets")
_l2 = importlib.import_module("orchestration.defs.2_materials.tertiary.british_isles_tertiary_materials")

bitertiary_bulk_scrape = _l1.bitertiary_bulk_scrape
bitertiary_pre_research = _l1.bitertiary_pre_research
bitertiary_extract_courses = _l2.bitertiary_extract_courses
bitertiary_extract_modules = _l2.bitertiary_extract_modules
bitertiary_extract_programmes = _l2.bitertiary_extract_programmes

__all__ = [
    "bitertiary_bulk_scrape",
    "bitertiary_extract_courses",
    "bitertiary_extract_modules",
    "bitertiary_extract_programmes",
    "bitertiary_pre_research",
]
