"""Local subject & educational archive DLT sources (`dlt_sources.raw_files.local_archive`)."""
from __future__ import annotations

from .local_documents_by_subject import local_documents_by_subject_source
from .local_education_documents import local_education_documents_source

__all__ = [
    "local_documents_by_subject_source",
    "local_education_documents_source",
]
