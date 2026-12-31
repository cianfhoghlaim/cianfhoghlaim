"""Canonical `cocoindex_flows.curriculum` domain package.

Consolidates British Isles primary, secondary, tertiary, legal, and 4-stage
structured curriculum embedding flows across Ireland, England, Scotland, Wales,
Northern Ireland, and the Crown Dependencies.
"""

from __future__ import annotations

from . import (
    cross_subject,
    crown_dependencies_curriculum,
    four_stage_extraction,
    four_stage_factory,
    government_circulars,
    ocr_syllabus,
    scotland,
    structured_extraction_bridge,
    tertiary,
    wales_curriculum,
)

__all__ = [
    "cross_subject",
    "crown_dependencies_curriculum",
    "four_stage_extraction",
    "four_stage_factory",
    "government_circulars",
    "ocr_syllabus",
    "scotland",
    "structured_extraction_bridge",
    "tertiary",
    "wales_curriculum",
]
