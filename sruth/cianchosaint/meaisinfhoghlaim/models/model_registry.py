"""Thin re-export of the canonical platform MODEL_REGISTRY for sruth/cianchosaint.

Deduplicates the historical forked registry so all cianchosaint agents and
pipelines share the single Google AI Ultra -> Vertex AI -> Unsloth Gemma 4
source of truth.
"""

from __future__ import annotations

from cianfhoghlaim.model_registry import (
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
from meaisinfhoghlaim.models.registry import ModelBackend, OCRModel

__all__ = [
    "CLASSICAL_OCR",
    "FALLBACK_CHAIN_TEXT_LLM",
    "FALLBACK_CHAIN_VISION_LLM",
    "GOOGLE_AI_ULTRA_MODELS",
    "MODEL_REGISTRY",
    "ModelBackend",
    "ModelFamily",
    "ModelProfile",
    "ModelRegistryEntry",
    "ModelRole",
    "OCRModel",
    "TEXT_MODELS",
    "VISION_MODELS",
    "filter_models",
    "model_for",
]
