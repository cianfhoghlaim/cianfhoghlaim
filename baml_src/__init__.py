"""`baml_src` — Canonical BAML schema source & shared Python helpers for Cianfhoghlaim.

Compiled via `baml-cli generate --from baml_src` (or `mise run baml:generate`) into:
  - `baml_client/`    (Python Pydantic v2 async/sync clients)
  - `baml_client_ts/` (TypeScript + Zod schemas)

Re-exports canonical lakehouse naming helpers (`dltq_naming`) and 3-tier client
metadata (`CANONICAL_CLIENTS`) for Python consumers.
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
