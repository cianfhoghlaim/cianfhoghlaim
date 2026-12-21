"""Thin backwards-compatibility re-export shim -> `dlt_sources.lexicographic.vernaculars.clarin_uk`."""
from __future__ import annotations

from ...lexicographic.vernaculars.clarin_uk import (
    CLARIN_UK_ENDPOINTS,
    clarin_uk_corpus_metadata,
    clarin_uk_source,
)

__all__ = [
    "CLARIN_UK_ENDPOINTS",
    "clarin_uk_corpus_metadata",
    "clarin_uk_source",
]
