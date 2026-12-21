"""Thin backwards-compatibility re-export shim -> `dlt_sources.lexicographic.duchas`."""
from __future__ import annotations

from ..lexicographic.duchas import _get_duchas_factory, duchas_source

__all__ = ["_get_duchas_factory", "duchas_source"]
