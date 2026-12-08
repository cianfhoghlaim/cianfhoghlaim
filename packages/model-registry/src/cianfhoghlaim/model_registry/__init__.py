"""Bridge re-export for the canonical platform MODEL_REGISTRY.

Canonical 3-tier Google AI Ultra -> Vertex AI -> Unsloth Studio Gemma 4 chain:
  1. Google AI Ultra / AI Studio: ``gemini-4-carbon-aistudio``, ``gemini-4-neon-aistudio``, ``gemini-3.5-flash-aistudio``, ``gemini-3.5-flash-lite``
  2. Vertex AI Gemini: ``gemini-3.5-flash``
  3. Local Unsloth Studio Gemma 4: ``gemma-4-26b-a4b`` / ``gemma-4-12b`` / ``gemma-4-e4b`` / ``gemma-4-e2b``
"""

from meaisinfhoghlaim.models.model_registry import (
    CLASSICAL_OCR,
    FALLBACK_CHAIN_TEXT_LLM,
    FALLBACK_CHAIN_VISION_LLM,
    GOOGLE_AI_ULTRA_MODELS,
    MODEL_REGISTRY,
    TEXT_MODELS,
    VISION_MODELS,
    ModelFamily,
    ModelProfile,
    ModelRegistryEntry,
    ModelRole,
    filter_models,
    model_for,
)

__all__ = [
    "CLASSICAL_OCR",
    "FALLBACK_CHAIN_TEXT_LLM",
    "FALLBACK_CHAIN_VISION_LLM",
    "GOOGLE_AI_ULTRA_MODELS",
    "MODEL_REGISTRY",
    "ModelFamily",
    "ModelProfile",
    "ModelRegistryEntry",
    "ModelRole",
    "TEXT_MODELS",
    "VISION_MODELS",
    "filter_models",
    "model_for",
]
