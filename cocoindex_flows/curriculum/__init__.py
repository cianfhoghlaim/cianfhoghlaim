"""Canonical `cocoindex_flows.curriculum` domain package.

Consolidates British Isles primary, secondary, tertiary, legal, and 4-stage
BAML curriculum embedding flows across Ireland, England, Scotland, Wales,
Northern Ireland, and the Crown Dependencies.
"""

from __future__ import annotations

from . import (
    baml_integration,
    cross_subject,
    crown_dependencies_curriculum,
    england,
    four_stage_extraction,
    four_stage_factory,
    government_circulars,
    ireland,
    law_ie,
    northern_ireland_curriculum,
    ocr_syllabus,
    scotland,
    tertiary,
    wales_curriculum,
)

__all__ = [
    "baml_integration",
    "cross_subject",
    "crown_dependencies_curriculum",
    "england",
    "four_stage_extraction",
    "four_stage_factory",
    "government_circulars",
    "ireland",
    "law_ie",
    "northern_ireland_curriculum",
    "ocr_syllabus",
    "scotland",
    "tertiary",
    "wales_curriculum",
]
