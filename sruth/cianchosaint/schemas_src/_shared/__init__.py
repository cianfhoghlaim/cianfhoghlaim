"""`schemas_src._shared` — Cianchosaint shared helpers bridged to monorepo `schemas_src._shared`."""
from __future__ import annotations

from pathlib import Path
from pkgutil import extend_path

__path__ = extend_path(__path__, __name__)
_MONOREPO_SHARED = str(Path(__file__).resolve().parents[4] / "schemas_src" / "_shared")
if Path(_MONOREPO_SHARED).is_dir() and _MONOREPO_SHARED not in __path__:
    __path__.append(_MONOREPO_SHARED)

from .clients import (  # noqa: E402
    CANONICAL_CLIENTS,
    BIEPV3Extract,
    BIEPV3ExtractFast,
    BIEPV3ExtractStrong,
    BIEPV3LocalFallback,
    BIEPV3VertexFallback,
    BIEPV3Vision,
)
from .dltq_naming import (  # noqa: E402
    DUCKLAKE_NAMESPACE,
    QUADRANTS,
    to_dlq_cognee_dataset,
    to_dlq_lance_table,
    to_dlq_table_name,
)
from .dltq_naming_legacy import legacy_to_dlq_table_name  # noqa: E402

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
