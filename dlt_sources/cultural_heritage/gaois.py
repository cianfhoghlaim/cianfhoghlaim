"""Thin backwards-compatibility re-export shim -> `dlt_sources.lexicographic.gaois`."""
from __future__ import annotations

from ..lexicographic.gaois import (
    LOGAINM_COUNTIES,
    ainm_source,
    gaois_combined_source,
    logainm_source,
    tearma_source,
)

__all__ = [
    "LOGAINM_COUNTIES",
    "ainm_source",
    "gaois_combined_source",
    "logainm_source",
    "tearma_source",
]
