"""Thin backwards-compatibility re-export shim -> `dlt_sources.language_models.universal_dependencies`."""
from __future__ import annotations

from ..language_models.universal_dependencies import (
    CELTIC_TREEBANKS,
    extract_mutation_features,
    extract_verb_features,
    ud_source,
)

__all__ = [
    "CELTIC_TREEBANKS",
    "extract_mutation_features",
    "extract_verb_features",
    "ud_source",
]
