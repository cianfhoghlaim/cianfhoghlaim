"""dlt_sources.education.tertiary.uog.personal_archive — UoG personal archive.

Delegating re-export of the canonical source at
`dlt_sources.british_isles.republic_of_ireland.education.university.personal_archive.uog_personal_archive_source`.
"""
from __future__ import annotations

from dlt_sources.british_isles.republic_of_ireland.education.university.personal_archive.uog_personal_archive_source import (
    UniversityPersonalArchiveConfig,
    create_uog_personal_archive_pipeline,
    personal_archive_source,
    run_uog_personal_archive_pipeline,
    uog_personal_archive_case_study,
)

uog_personal_archive_source = uog_personal_archive_case_study

__all__ = [
    "UniversityPersonalArchiveConfig",
    "create_uog_personal_archive_pipeline",
    "personal_archive_source",
    "run_uog_personal_archive_pipeline",
    "uog_personal_archive_case_study",
    "uog_personal_archive_source",
]
