"""Ireland Early Years, Primary, Junior Cycle & Leaving Certificate CocoIndex 1.4 flows."""

from __future__ import annotations

from .aistear import AISTEAR_RAW_ROOT, AISTEAR_TABLE_NAME, AistearChunk, aistear_app
from .junior_cycle import (
    JC_LANGUAGES,
    JC_SUBJECTS,
    JC_YEARS,
    JCChunk,
    jc_subject_embedding_flow,
)
from .lc_subjects import (
    LC_SUBJECT_CONFIG,
    SUBJECTS_CONFIG,
    LCSubjectConfig,
    SubjectChunk,
    query_lc_subject,
)

__all__ = [
    "AISTEAR_RAW_ROOT",
    "AISTEAR_TABLE_NAME",
    "JC_LANGUAGES",
    "JC_SUBJECTS",
    "JC_YEARS",
    "LC_SUBJECT_CONFIG",
    "SUBJECTS_CONFIG",
    "AistearChunk",
    "JCChunk",
    "LCSubjectConfig",
    "SubjectChunk",
    "aistear_app",
    "jc_subject_embedding_flow",
    "query_lc_subject",
]
