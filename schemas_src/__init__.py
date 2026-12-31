"""`schemas_src` — Canonical Pydantic v2 + HF Transformers structured schema registry.

Replaces `schemas_src/` and generated `schemas_src/` with native Python Pydantic v2
models (`schemas_src.types`) and `@structured_extractor` callables
(`schemas_src.extractors`). Zero legacy compiler runtime dependency.
"""
from __future__ import annotations

from ._shared import (
    CANONICAL_CLIENTS,
    DUCKLAKE_NAMESPACE,
    QUADRANTS,
    BIEPV3Extract,
    BIEPV3ExtractFast,
    BIEPV3ExtractStrong,
    BIEPV3LocalFallback,
    BIEPV3VertexFallback,
    BIEPV3Vision,
    legacy_to_dlq_table_name,
    to_dlq_cognee_dataset,
    to_dlq_lance_table,
    to_dlq_table_name,
)
from . import extractors, types

__all__ = [
    "CANONICAL_CLIENTS",
    "DUCKLAKE_NAMESPACE",
    "QUADRANTS",
    "BIEPV3Extract",
    "BIEPV3ExtractFast",
    "BIEPV3ExtractStrong",
    "BIEPV3LocalFallback",
    "BIEPV3VertexFallback",
    "BIEPV3Vision",
    "extractors",
    "legacy_to_dlq_table_name",
    "to_dlq_cognee_dataset",
    "to_dlq_lance_table",
    "to_dlq_table_name",
    "types",
]
