"""dlt_sources.education.tertiary.uog.exam_papers — University of Galway exam papers.

Delegating re-export of the canonical source at
`dlt_sources.british_isles.republic_of_ireland.education.university.exam_papers.uog_exam_papers_source`.
"""
from __future__ import annotations

from dlt_sources.british_isles.republic_of_ireland.education.university.exam_papers.uog_exam_papers_source import (
    uog_exam_papers_source,
    V1_SCHOOL_WHITELIST,
    all_schools_source,
    computer_science_source,
    create_uog_exam_papers_pipeline,
    msc_ai_source,
    run_uog_exam_papers_pipeline,
)

__all__ = [
    "V1_SCHOOL_WHITELIST",
    "all_schools_source",
    "computer_science_source",
    "create_uog_exam_papers_pipeline",
    "msc_ai_source",
    "run_uog_exam_papers_pipeline",
    "uog_exam_papers_source",
]
