"""Bridge re-export for the canonical platform MODEL_REGISTRY.

Canonical model fallback chain:
  1. Gemini API (AI Studio: ``gemini-3.5-flash-aistudio``)
  2. Vertex AI Gemini (``gemini-3.5-flash``)
  3. Local Unsloth Studio Gemma 4 (``gemma-4-26b-a4b`` / ``gemma-4-e4b``)
"""

from meaisinfhoghlaim.models.model_registry import (
    MODEL_REGISTRY,
    ModelFamily,
    ModelProfile,
    ModelRegistryEntry,
    ModelRole,
)

FALLBACK_CHAIN_TEXT_LLM: tuple[str, ...] = (
    "gemini-3.5-flash-aistudio",
    "gemini-3.5-flash",
    "gemma-4-26b-a4b",
    "gemma-4-e4b",
)

__all__ = [
    "FALLBACK_CHAIN_TEXT_LLM",
    "MODEL_REGISTRY",
    "ModelFamily",
    "ModelProfile",
    "ModelRegistryEntry",
    "ModelRole",
]
