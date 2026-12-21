"""Shared meaisinfhoghlaim fleet configuration, OCR/HTR tools, and Google ADK educational agents."""
from __future__ import annotations

from typing import Any

from .celtic_bonus import (
    ALL_CELTIC_AND_INSULAR_VERNACULARS,
    CELTIC_MULTIPLIER,
    JURISDICTION_NATIVE_VERNACULARS,
    STANDARD_MULTIPLIER,
    AnamReward,
    calculate_anam_reward,
    is_native_vernacular_for_jurisdiction,
    normalize_jurisdiction,
    normalize_language,
)
from .config import TuathaConfig
from .docling_grid_segmenter import DetectedGrid, GridCell, detect_grid, extract_markdown_with_grid

_EDUCATIONAL_EXPORTS = frozenset(
    {
        "AGENT_REGISTRY",
        "RUNNERS",
        "alignment_worker_agent",
        "eval_orchestrator_agent",
        "htr_fine_tuner_agent",
        "ocr_router_agent",
        "run_alignment",
        "run_eval",
        "run_htr_finetune",
        "run_ocr_router",
        "run_schema_extract",
        "schema_extractor_agent",
    }
)
_TOOL_EXPORTS = frozenset(
    {
        "DEPRECATED_TOOL_ALIASES",
        "PRIMARY_OCR_TOOLS",
        "TOOL_REGISTRY",
        "get_tool",
        "list_tools",
        "ocr_docling",
        "ocr_gemma4_26b",
        "ocr_gemma4_e4b",
        "ocr_unstract",
    }
)


def __getattr__(name: str) -> Any:
    if name in _EDUCATIONAL_EXPORTS:
        from . import educational

        return getattr(educational, name)
    if name in _TOOL_EXPORTS:
        from . import tools

        return getattr(tools, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "AGENT_REGISTRY",
    "ALL_CELTIC_AND_INSULAR_VERNACULARS",
    "CELTIC_MULTIPLIER",
    "DEPRECATED_TOOL_ALIASES",
    "JURISDICTION_NATIVE_VERNACULARS",
    "PRIMARY_OCR_TOOLS",
    "RUNNERS",
    "STANDARD_MULTIPLIER",
    "TOOL_REGISTRY",
    "AnamReward",
    "DetectedGrid",
    "GridCell",
    "TuathaConfig",
    "alignment_worker_agent",
    "calculate_anam_reward",
    "detect_grid",
    "eval_orchestrator_agent",
    "extract_markdown_with_grid",
    "get_tool",
    "htr_fine_tuner_agent",
    "is_native_vernacular_for_jurisdiction",
    "list_tools",
    "normalize_jurisdiction",
    "normalize_language",
    "ocr_docling",
    "ocr_gemma4_26b",
    "ocr_gemma4_e4b",
    "ocr_router_agent",
    "ocr_unstract",
    "run_alignment",
    "run_eval",
    "run_htr_finetune",
    "run_ocr_router",
    "run_schema_extract",
    "schema_extractor_agent",
]
