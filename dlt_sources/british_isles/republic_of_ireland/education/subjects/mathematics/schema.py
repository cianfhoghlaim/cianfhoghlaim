"""Mathematics typed Pydantic v2 schema exports (`subjects/mathematics/schema.py`)."""
from __future__ import annotations

from .._structured_schema_base import build_subject_schema_exports

_EXPORTS = build_subject_schema_exports("Math", "Mathematics")
globals().update(_EXPORTS)
__all__ = sorted(_EXPORTS.keys())
