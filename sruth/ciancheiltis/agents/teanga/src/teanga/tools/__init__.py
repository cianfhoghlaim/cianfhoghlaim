"""Teanga tools — deterministic + DuckDB / LanceDB / LiteLLM-backed Celtic language tool surface."""
from __future__ import annotations

from .celtic_corpus_search import celtic_corpus_search
from .duchas_htr import duchas_htr_transcribe
from .gaelic_translate import gaelic_translate
from .lexicographer import lexicographer_lookup
from .ncca_syllabus_lookup import ncca_syllabus_lookup
from .toponym_resolver import toponym_resolve

__all__ = [
    "celtic_corpus_search",
    "duchas_htr_transcribe",
    "gaelic_translate",
    "lexicographer_lookup",
    "ncca_syllabus_lookup",
    "toponym_resolve",
]
