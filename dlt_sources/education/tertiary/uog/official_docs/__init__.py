"""dlt_sources.education.tertiary.uog.official_docs — UoG official docs.

Delegating re-export of the canonical source at
`dlt_sources.british_isles.republic_of_ireland.education.university.official_docs.uog_official_docs_source`.
"""
from __future__ import annotations

from dlt_sources.british_isles.republic_of_ireland.education.university.official_docs.uog_official_docs_source import (
    uog_official_docs_source,
    UOG_OFFICIAL_HOMEPAGES,
    academic_register,
    create_uog_official_docs_pipeline,
    exam_board_minutes,
    key_pages,
    official_documents,
    run_uog_official_docs_pipeline,
    url_discovery_log,
)

__all__ = [
    "UOG_OFFICIAL_HOMEPAGES",
    "academic_register",
    "create_uog_official_docs_pipeline",
    "exam_board_minutes",
    "key_pages",
    "official_documents",
    "run_uog_official_docs_pipeline",
    "uog_official_docs_source",
    "url_discovery_log",
]
