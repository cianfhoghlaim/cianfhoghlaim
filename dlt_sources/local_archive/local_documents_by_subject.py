"""Thin backwards-compatibility re-export shim -> `dlt_sources.raw_files.local_archive.local_documents_by_subject`."""
from __future__ import annotations

from ..raw_files.local_archive.local_documents_by_subject import (
    local_documents_by_subject_source,
)

__all__ = ["local_documents_by_subject_source"]
