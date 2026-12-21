"""Backward-compatibility re-export shim — merged into `agents.tools.translation`."""
from __future__ import annotations

from .translation import (
    CELTIC_LANGUAGES,
    IRISH_DIALECTS,
    TranslationTools,
    translate_to_english,
    translate_to_irish,
)

__all__ = [
    "CELTIC_LANGUAGES",
    "IRISH_DIALECTS",
    "TranslationTools",
    "translate_to_english",
    "translate_to_irish",
]
