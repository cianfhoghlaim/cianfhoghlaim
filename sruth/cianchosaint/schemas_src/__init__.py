"""`schemas_src` — Cianchosaint extension bridged to monorepo canonical `schemas_src`."""
from __future__ import annotations

from pathlib import Path
from pkgutil import extend_path

__path__ = extend_path(__path__, __name__)
_MONOREPO_SCHEMAS = str(Path(__file__).resolve().parents[3] / "schemas_src")
if Path(_MONOREPO_SCHEMAS).is_dir() and _MONOREPO_SCHEMAS not in __path__:
    __path__.append(_MONOREPO_SCHEMAS)

from . import extractors, types  # noqa: E402
from ._shared import (  # noqa: E402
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
    "extractors",
    "legacy_to_dlq_table_name",
    "to_dlq_cognee_dataset",
    "to_dlq_lance_table",
    "to_dlq_table_name",
    "types",
]
