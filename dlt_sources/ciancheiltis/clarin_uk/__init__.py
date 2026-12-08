"""dlt_sources.ciancheiltis.clarin_uk — CLARIN-UK & OTA Celtic corpus DLT source.

Ingests OAI-PMH and corpus metadata records from CLARIN-UK, the Oxford Text
Archive (OTA), and British Isles minority language repositories covering
Welsh (cy), Scottish Gaelic (gd), Manx (gv), Cornish (kw), and Ulster Scots (uls).
Supports ``USE_LOCAL_SCRAPES=true`` local JSON/JSONL cache replay.
"""
from __future__ import annotations

from .source import (
    CLARIN_UK_ENDPOINTS,
    clarin_uk_corpus_metadata,
    clarin_uk_source,
)

__all__ = [
    "CLARIN_UK_ENDPOINTS",
    "clarin_uk_corpus_metadata",
    "clarin_uk_source",
]
