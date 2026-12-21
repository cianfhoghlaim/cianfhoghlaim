"""Backward-compatibility re-export shim for `agents.services.baml_pipeline`."""
from __future__ import annotations

from agents.services.baml_pipeline import (
    HAS_BAML_CLIENT,
    LITELLM_BASE_URL,
    LITELLM_MASTER_KEY,
    EnhancedBAMLExtractionPipeline,
)

__all__ = [
    "HAS_BAML_CLIENT",
    "LITELLM_BASE_URL",
    "LITELLM_MASTER_KEY",
    "EnhancedBAMLExtractionPipeline",
]
