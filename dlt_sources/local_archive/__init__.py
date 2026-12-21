"""Thin backwards-compatibility re-export shim -> `dlt_sources.raw_files.local_archive`."""
from __future__ import annotations

from ..raw_files.local_archive import (
    local_documents_by_subject_source,
    local_education_documents_source,
)

__all__ = [
    "local_documents_by_subject_source",
    "local_education_documents_source",
]
