"""Thin backwards-compatibility re-export shim -> `dlt_sources.raw_files.local_archive._local_documents_helpers`."""
from __future__ import annotations

from ..raw_files.local_archive._local_documents_helpers import (
    _compute_file_hash,
    _extract_content,
    _extract_text_from_code,
    _extract_text_from_pdf,
    _extract_text_from_word,
    _scan_directory,
)

__all__ = [
    "_compute_file_hash",
    "_extract_content",
    "_extract_text_from_code",
    "_extract_text_from_pdf",
    "_extract_text_from_word",
    "_scan_directory",
]
