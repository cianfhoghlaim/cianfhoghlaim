"""Applied Mathematics typed BAML schema exports (`subjects/applied_mathematics/schema.py`)."""
from __future__ import annotations

from .._baml_schema_base import build_subject_schema_exports

_EXPORTS = build_subject_schema_exports("Appm", "AppliedMaths")
globals().update(_EXPORTS)
__all__ = sorted(_EXPORTS.keys())
