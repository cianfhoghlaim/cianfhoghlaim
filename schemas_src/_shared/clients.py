"""Canonical Python-side 3-tier Pydantic client bindings (`schemas_src/_shared/clients.py`).

Resolves the active BIEP v3 and 3-tier Pydantic clients (`GoogleAIUltraCarbon` /
`GoogleAIUltraNeon` / `AIStudioGemini35FlashLite` -> `VertexGemini35Flash` ->
`UnslothGemma4`) dynamically from `cianfhoghlaim.model_registry.MODEL_REGISTRY`.
"""
from __future__ import annotations

from typing import Any

_TIER1_DEFAULT_FALLBACK = "gemini-4-neon-aistudio"
_TIER1_STRONG_FALLBACK = "gemini-4-carbon-aistudio"
_TIER1_FAST_FALLBACK = "gemini-4-hydrogen-aistudio"
_TIER2_VERTEX_FALLBACK = "gemini-3.5-flash"
_TIER3_LOCAL_FALLBACK = "gemma-4-26b-a4b"
_TIER3_VISION_FALLBACK = "local/ocr/gemma-4-26B-A4B-vision"


def _resolve_role(family: str, role: str, fallback: str) -> str:
    """Resolve `(family, role)` from `MODEL_REGISTRY` with safe offline fallback."""
    try:
        from cianfhoghlaim.model_registry import MODEL_REGISTRY

        return MODEL_REGISTRY.resolve(family, role)
    except Exception:
        return fallback


def _resolve_ocr_vision_default() -> str:
    """Resolve canonical Gemma 4 26B-A4B vision OCR route from `MODEL_REGISTRY`."""
    try:
        from cianfhoghlaim.model_registry import MODEL_REGISTRY

        entry = MODEL_REGISTRY.get("comic-scholarship-vlm")
        if entry is not None and entry.litellm_alias:
            return entry.litellm_alias
        return _TIER3_VISION_FALLBACK
    except Exception:
        return _TIER3_VISION_FALLBACK


BIEPV3Extract: str = _resolve_role("text_llm", "default", _TIER1_DEFAULT_FALLBACK)
BIEPV3ExtractStrong: str = _resolve_role("text_llm", "strong", _TIER1_STRONG_FALLBACK)
BIEPV3ExtractFast: str = _resolve_role("text_llm", "fast", _TIER1_FAST_FALLBACK)
BIEPV3VertexFallback: str = _resolve_role("text_llm", "vertex_fallback", _TIER2_VERTEX_FALLBACK)
BIEPV3LocalFallback: str = _resolve_role("text_llm", "fallback", _TIER3_LOCAL_FALLBACK)
BIEPV3Vision: str = _resolve_ocr_vision_default()

CANONICAL_CLIENTS: dict[str, dict[str, Any]] = {
    "Primary": {
        "model": BIEPV3Extract,
        "fallback_chain": (BIEPV3Extract, BIEPV3VertexFallback, BIEPV3LocalFallback),
        "retries": 3,
        "timeout_s": 60,
        "max_tokens": 2048,
    },
    "BIEPV3Extract": {
        "model": BIEPV3Extract,
        "fallback_chain": (BIEPV3Extract, BIEPV3VertexFallback, BIEPV3LocalFallback),
        "retries": 3,
        "timeout_s": 60,
        "max_tokens": 2048,
    },
    "BIEPV3ExtractStrong": {
        "model": BIEPV3ExtractStrong,
        "fallback_chain": (
            BIEPV3ExtractStrong,
            BIEPV3Extract,
            BIEPV3VertexFallback,
            BIEPV3LocalFallback,
        ),
        "retries": 3,
        "timeout_s": 120,
        "max_tokens": 4096,
    },
    "BIEPV3ExtractFast": {
        "model": BIEPV3ExtractFast,
        "fallback_chain": (
            BIEPV3ExtractFast,
            BIEPV3Extract,
            BIEPV3VertexFallback,
            BIEPV3LocalFallback,
        ),
        "retries": 2,
        "timeout_s": 30,
        "max_tokens": 1024,
    },
    "BIEPV3Vision": {
        "model": BIEPV3Vision,
        "fallback_chain": (BIEPV3Extract, BIEPV3VertexFallback, BIEPV3Vision),
        "retries": 5,
        "timeout_s": 180,
        "max_tokens": 8192,
    },
}

__all__ = [
    "CANONICAL_CLIENTS",
    "BIEPV3Extract",
    "BIEPV3ExtractFast",
    "BIEPV3ExtractStrong",
    "BIEPV3LocalFallback",
    "BIEPV3VertexFallback",
    "BIEPV3Vision",
]
