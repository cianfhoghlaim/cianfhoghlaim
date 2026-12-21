"""Backward-compatibility re-export shim — merged into `agents.tools.curriculum`."""
from __future__ import annotations

from .curriculum import (
    CurriculumComparison,
    CurriculumSearchResult,
    compare_curricula,
    find_similar_content,
    get_curriculum_subjects,
    get_learning_outcomes,
    search_curriculum,
)

__all__ = [
    "CurriculumComparison",
    "CurriculumSearchResult",
    "compare_curricula",
    "find_similar_content",
    "get_curriculum_subjects",
    "get_learning_outcomes",
    "search_curriculum",
]
