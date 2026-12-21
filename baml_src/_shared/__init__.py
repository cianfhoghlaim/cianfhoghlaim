"""`baml_src._shared` — Shared BAML naming contracts, 3-tier client bindings, and prompt templates."""
from __future__ import annotations

from .clients import (
    CANONICAL_CLIENTS,
    BIEPV3Extract,
    BIEPV3ExtractFast,
    BIEPV3ExtractStrong,
    BIEPV3LocalFallback,
    BIEPV3VertexFallback,
    BIEPV3Vision,
)
from .dltq_naming import (
    DUCKLAKE_NAMESPACE,
    QUADRANTS,
    legacy_to_dlq_table_name,
    to_dlq_cognee_dataset,
    to_dlq_lance_table,
    to_dlq_table_name,
)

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
    "legacy_to_dlq_table_name",
    "to_dlq_cognee_dataset",
    "to_dlq_lance_table",
    "to_dlq_table_name",
]
