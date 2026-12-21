"""dlt_sources.language_models — NLP / Universal Dependencies treebank sources.

Canonical home for Universal Dependencies (CoNLL-U) treebanks and UDPipe
extensions across the Celtic languages (ga, gd, cy, br, kw, gv).
"""
from __future__ import annotations

from . import ud_extensions_ga, ud_parse, universal_dependencies
from .ud_extensions_ga import ud_extensions_ga_source
from .ud_parse import ud_parse_source
from .universal_dependencies import CELTIC_TREEBANKS, ud_source

universal_dependencies_source = ud_source

__all__ = [
    "CELTIC_TREEBANKS",
    "ud_extensions_ga",
    "ud_extensions_ga_source",
    "ud_parse",
    "ud_parse_source",
    "ud_source",
    "universal_dependencies",
    "universal_dependencies_source",
]
