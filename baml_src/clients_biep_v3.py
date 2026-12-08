"""BIEP v3 canonical BAML clients (Google AI Ultra -> Vertex AI -> Unsloth Gemma 4).

The 3 canonical clients are wired in `baml_src/clients.baml` and all active
BIEP v3 jurisdiction functions route through them. Resolved from
`cianfhoghlaim.model_registry.MODEL_REGISTRY` at import time:

  BIEPV3Extract        -> text_llm/default       -> "gemini-3.5-flash-aistudio"
  BIEPV3ExtractStrong  -> text_llm/strong        -> "gemini-4-carbon-aistudio"
  BIEPV3Vision         -> ocr_vision/gemma4_vision -> "local/ocr/gemma-4-26B-A4B-vision"
"""
from __future__ import annotations

_BIEPV3_EXTRACT_FALLBACK = "gemini-3.5-flash-aistudio"
_BIEPV3_EXTRACT_STRONG_FALLBACK = "gemini-4-carbon-aistudio"
_BIEPV3_VISION_FALLBACK = "local/ocr/gemma-4-26B-A4B-vision"


def _resolve_text_llm_default() -> str:
    """Resolve text_llm/default from MODEL_REGISTRY."""
    try:
        from cianfhoghlaim.model_registry import MODEL_REGISTRY

        return MODEL_REGISTRY.resolve("text_llm", "default")
    except Exception:  # noqa: BLE001
        return _BIEPV3_EXTRACT_FALLBACK


def _resolve_text_llm_strong() -> str:
    """Resolve text_llm/strong (Google AI Ultra Gemini 4 Carbon) from MODEL_REGISTRY."""
    try:
        from cianfhoghlaim.model_registry import MODEL_REGISTRY

        return MODEL_REGISTRY.resolve("text_llm", "strong")
    except Exception:  # noqa: BLE001
        return _BIEPV3_EXTRACT_STRONG_FALLBACK


def _resolve_ocr_vision_default() -> str:
    """Resolve canonical Gemma 4 26B-A4B vision OCR route from MODEL_REGISTRY."""
    try:
        from cianfhoghlaim.model_registry import MODEL_REGISTRY

        entry = MODEL_REGISTRY.get("comic-scholarship-vlm")
        if entry is not None and entry.litellm_alias:
            return entry.litellm_alias
        return _BIEPV3_VISION_FALLBACK
    except Exception:  # noqa: BLE001
        return _BIEPV3_VISION_FALLBACK


BIEPV3Extract = _resolve_text_llm_default()
BIEPV3ExtractStrong = _resolve_text_llm_strong()
BIEPV3Vision = _resolve_ocr_vision_default()

CANONICAL_CLIENTS = {
    "BIEPV3Extract": {
        "model": BIEPV3Extract,
        "retries": 3,
        "timeout_s": 60,
        "max_tokens": 2048,
    },
    "BIEPV3ExtractStrong": {
        "model": BIEPV3ExtractStrong,
        "retries": 3,
        "timeout_s": 120,
        "max_tokens": 4096,
    },
    "BIEPV3Vision": {
        "model": BIEPV3Vision,
        "retries": 5,
        "timeout_s": 180,
        "max_tokens": 8192,
    },
}

__all__ = [
    "BIEPV3Extract",
    "BIEPV3ExtractStrong",
    "BIEPV3Vision",
    "CANONICAL_CLIENTS",
]
