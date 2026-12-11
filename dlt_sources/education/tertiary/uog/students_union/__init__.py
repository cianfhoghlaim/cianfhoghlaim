"""dlt_sources.education.tertiary.uog.students_union — UoG Students' Union.

Delegating re-export of the canonical source at
`dlt_sources.british_isles.republic_of_ireland.education.university.official_docs.uog_students_union_source`.
"""
from __future__ import annotations

from dlt_sources.british_isles.republic_of_ireland.education.university.official_docs.uog_students_union_source import (
    uog_students_union_source,
    UOG_SU_BASE,
    UOG_SU_CANONICAL_POLICIES,
    class_rep_handbooks,
    create_uog_students_union_pipeline,
    run_uog_students_union_pipeline,
    students_union_documents,
)

__all__ = [
    "UOG_SU_BASE",
    "UOG_SU_CANONICAL_POLICIES",
    "class_rep_handbooks",
    "create_uog_students_union_pipeline",
    "run_uog_students_union_pipeline",
    "students_union_documents",
    "uog_students_union_source",
]
