"""Celtic & insular vernacular DLT sources (`dlt_sources.lexicographic.vernaculars`)."""
from __future__ import annotations

from .breton_vernacular import BRETON_VERNACULAR_URLS, breton_vernacular_source
from .clarin_uk import CLARIN_UK_ENDPOINTS, clarin_uk_corpus_metadata, clarin_uk_source
from .cornish_vernacular import CORNISH_VERNACULAR_URLS, cornish_vernacular_source

__all__ = [
    "BRETON_VERNACULAR_URLS",
    "CLARIN_UK_ENDPOINTS",
    "CORNISH_VERNACULAR_URLS",
    "breton_vernacular_source",
    "clarin_uk_corpus_metadata",
    "clarin_uk_source",
    "cornish_vernacular_source",
]
