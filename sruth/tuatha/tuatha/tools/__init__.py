"""tuatha.tools — the canonical per-subject tool surface.

After the 2026-08-27 ANAM capture pipeline port + 3-corpus
expansion change (T1.7), the 40 per-subject tool stub files
were collapsed into a single `bind_subject_tools(<subject>)`
helper from `corpus_tools.py`. This module re-exports that
helper + the special `gaeilge_gramadach_review` tool
(gaeilge subject's 6th tool — the grammardóir reviewer).

Per the centralized-registry contract: no hardcoded model
strings anywhere; per-resolution via MODEL_REGISTRY.
"""
from __future__ import annotations

# The single canonical helper — `bind_subject_tools(<subject>)`
# returns the 5 async callables (syllabus / past_paper /
# marking_scheme / formative_item / response_score).
from .corpus_tools import (  # type: ignore
    bind_subject_tools,
    formative_item_generate,
    marking_scheme_lookup,
    past_paper_lookup,
    response_score,
    syllabus_lookup,
)

TOOLS = {
    "syllabus_lookup": syllabus_lookup,
    "past_paper_lookup": past_paper_lookup,
    "marking_scheme_lookup": marking_scheme_lookup,
    "formative_item_generate": formative_item_generate,
    "response_score": response_score,
}

# The gaeilge grammardóir reviewer — the 6th tool for the
# gaeilge subject. Lifted to module level so the gaeilge
# subject agent can register it as an additional tool.
try:
    from .gaeilge_gramadach_review import review_gael_gramadach  # type: ignore

    _GRAMADACH_AVAILABLE = True
except ImportError:
    review_gael_gramadach = None  # type: ignore
    _GRAMADACH_AVAILABLE = False


__all__ = [
    "TOOLS",
    "bind_subject_tools",
    "formative_item_generate",
    "marking_scheme_lookup",
    "past_paper_lookup",
    "response_score",
    "review_gael_gramadach",
    "syllabus_lookup",
]
