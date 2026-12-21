"""Backward-compatibility re-export shim — merged into `agents.tools.translation`."""
from __future__ import annotations

from .translation import (
    TEARMA_DOMAINS,
    DomainInfo,
    TerminologyEntry,
    compare_terminology,
    get_available_domains,
    get_domain_terms,
    lookup_tearma,
    search_terminology,
)

__all__ = [
    "TEARMA_DOMAINS",
    "DomainInfo",
    "TerminologyEntry",
    "compare_terminology",
    "get_available_domains",
    "get_domain_terms",
    "lookup_tearma",
    "search_terminology",
]
