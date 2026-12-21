"""Unified CocoIndex 1.4 App factory package (`cocoindex_flows._factory`)."""

from __future__ import annotations

from ..curriculum._factory import (
    JURISDICTION_CONFIG,
    BIEducationChunk,
    BIEducationFlowSpec,
    BIJurisdictionConfig,
    build_bi_education_app,
)
from .unified_factory import CorpusChunkRow, FlowSpec, build_corpus_app

__all__ = [
    "JURISDICTION_CONFIG",
    "BIEducationChunk",
    "BIEducationFlowSpec",
    "BIJurisdictionConfig",
    "CorpusChunkRow",
    "FlowSpec",
    "build_bi_education_app",
    "build_corpus_app",
]
