"""Backwards-compatible re-export shim for `schemas_src._shared.dltq_naming`.

Consolidated into `schemas_src/_shared/dltq_naming.py`; retained so downstream
callers importing `schemas_src._shared.dltq_naming_legacy` never break.
"""
from __future__ import annotations

from .dltq_naming import _LEGACY_FORMS, legacy_to_dlq_table_name

__all__ = ["_LEGACY_FORMS", "legacy_to_dlq_table_name"]
