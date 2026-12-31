"""Bridge re-export for the canonical platform MODEL_REGISTRY & Google AI primitives.

Canonical 3-tier Google AI Ultra -> Vertex AI -> Unsloth Studio Gemma 4 chain:
  1. Google AI Ultra / AI Studio: ``gemini-4-carbon-aistudio``, ``gemini-4-neon-aistudio``, ``gemini-4-hydrogen-aistudio``
  2. Vertex AI Gemini: ``gemini-3.5-flash``
  3. Local Unsloth Studio Gemma 4: ``gemma-4-26b-a4b`` / ``gemma-4-12b`` / ``gemma-4-e4b`` / ``gemma-4-e2b``
  Default embedder: ``google/embeddinggemma-2`` (768-d Matryoshka, bfloat16) with ``BAAI/bge-m3`` Celtic fallback.
"""
from __future__ import annotations

from cianfhoghlaim.model_registry.google_ai_primitives import (
    DEFAULT_DECISIONS_MODEL,
    DEFAULT_DEEP_RESEARCH_AGENT,
    BatchExtractionManifest,
    DecisionScore,
    DeepResearchRunResult,
    GeminiCorpusContextCache,
    GeminiDecisionsClassifier,
    InteractionsDeepResearchClient,
)
from cianfhoghlaim.model_registry.offline_registry import (
    OFFLINE_TEXT_CLIENTS,
    OFFLINE_VISION_CLIENTS,
    ZONE_B_MARKERS,
    build_structured_client_registry,
    is_offline_mode,
    is_zone_b_private,
)
from meaisinfhoghlaim.models.model_registry import (
    CLASSICAL_OCR,
    EMBEDDING_GEMMA_2_SPEC,
    FALLBACK_CHAIN_TEXT_LLM,
    FALLBACK_CHAIN_VISION_LLM,
    GOOGLE_AI_ULTRA_MODELS,
    MODEL_REGISTRY,
    TEANGA_VERNACULAR_MODELS,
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
    "DEFAULT_DECISIONS_MODEL",
    "DEFAULT_DEEP_RESEARCH_AGENT",
    "EMBEDDING_GEMMA_2_SPEC",
    "FALLBACK_CHAIN_TEXT_LLM",
    "FALLBACK_CHAIN_VISION_LLM",
    "GOOGLE_AI_ULTRA_MODELS",
    "MODEL_REGISTRY",
    "OFFLINE_TEXT_CLIENTS",
    "OFFLINE_VISION_CLIENTS",
    "TEANGA_VERNACULAR_MODELS",
    "TEXT_MODELS",
    "VISION_MODELS",
    "BatchExtractionManifest",
    "DecisionScore",
    "DeepResearchRunResult",
    "GeminiCorpusContextCache",
    "GeminiDecisionsClassifier",
    "InteractionsDeepResearchClient",
    "ModelFamily",
    "ModelProfile",
    "ModelRegistryEntry",
    "ModelRole",
    "ZONE_B_MARKERS",
    "build_structured_client_registry",
    "filter_models",
    "is_offline_mode",
    "is_zone_b_private",
    "model_for",
]
