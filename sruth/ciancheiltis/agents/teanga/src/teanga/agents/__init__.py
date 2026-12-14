"""Teanga ADK 10-agent specialist fleet."""
from __future__ import annotations

from .breton_translation_agent import breton_translation_agent, run_breton_translate
from .celtic_corpus_search_agent import celtic_corpus_search_agent, run_celtic_search
from .cornish_translation_agent import cornish_translation_agent, run_cornish_translate
from .duchas_htr_agent import duchas_htr_agent, run_duchas_htr
from .gaelic_lexicographer_agent import gaelic_lexicographer_agent, run_lex_lookup
from .irish_translation_agent import irish_translation_agent, run_irish_translate
from .manx_translation_agent import manx_translation_agent, run_manx_translate
from .ncca_syllabus_lookup_agent import ncca_syllabus_lookup_agent, run_ncca_lookup
from .scottish_gaelic_translation_agent import (
    run_scottish_gaelic_translate,
    scottish_gaelic_translation_agent,
)
from .toponym_resolution_agent import run_toponym, toponym_resolution_agent

TEANGA_AGENTS = (
    celtic_corpus_search_agent,
    duchas_htr_agent,
    gaelic_lexicographer_agent,
    irish_translation_agent,
    ncca_syllabus_lookup_agent,
    toponym_resolution_agent,
    scottish_gaelic_translation_agent,
    cornish_translation_agent,
    manx_translation_agent,
    breton_translation_agent,
)

__all__ = [
    "TEANGA_AGENTS",
    "breton_translation_agent",
    "celtic_corpus_search_agent",
    "cornish_translation_agent",
    "duchas_htr_agent",
    "gaelic_lexicographer_agent",
    "irish_translation_agent",
    "manx_translation_agent",
    "ncca_syllabus_lookup_agent",
    "run_breton_translate",
    "run_celtic_search",
    "run_cornish_translate",
    "run_duchas_htr",
    "run_irish_translate",
    "run_lex_lookup",
    "run_manx_translate",
    "run_ncca_lookup",
    "run_scottish_gaelic_translate",
    "run_toponym",
    "scottish_gaelic_translation_agent",
    "toponym_resolution_agent",
]
