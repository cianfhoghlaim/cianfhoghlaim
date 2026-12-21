"""Backward-compatibility re-export shim — merged into `agents.tools.corpus`."""
from __future__ import annotations

from .corpus import (
    CorpusStats,
    DictionaryEntry,
    SearchResult,
    get_corpus_stats,
    search_corpus_lancedb,
    search_duchas_collection,
    search_teanglann,
)

__all__ = [
    "CorpusStats",
    "DictionaryEntry",
    "SearchResult",
    "get_corpus_stats",
    "search_corpus_lancedb",
    "search_duchas_collection",
    "search_teanglann",
]
