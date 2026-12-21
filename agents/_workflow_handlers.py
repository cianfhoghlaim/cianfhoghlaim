"""Backward-compatibility re-export shim for `agents.core.dispatchers`."""
from __future__ import annotations

from agents.core.dispatchers import (
    LiteratureReviewQuery,
    ResearchQuery,
    StudyPlanContext,
    SummaryRequest,
    dispatch_deep_research,
    dispatch_literature_review,
    dispatch_study_plan,
    dispatch_summary,
)

__all__ = [
    "LiteratureReviewQuery",
    "ResearchQuery",
    "StudyPlanContext",
    "SummaryRequest",
    "dispatch_deep_research",
    "dispatch_literature_review",
    "dispatch_study_plan",
    "dispatch_summary",
]
