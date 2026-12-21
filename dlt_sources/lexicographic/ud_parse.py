"""Thin backwards-compatibility re-export shim -> `dlt_sources.language_models.ud_parse`."""
from __future__ import annotations

from ..language_models.ud_parse import UD_BASE_URLS, ud_parse_source

__all__ = ["UD_BASE_URLS", "ud_parse_source"]
