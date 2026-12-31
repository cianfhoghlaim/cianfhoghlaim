"""Thin re-export of the canonical platform model registries for sruth/cianchosaint."""

from __future__ import annotations

from cianfhoghlaim.model_registry import (
    FALLBACK_CHAIN_TEXT_LLM,
    FALLBACK_CHAIN_VISION_LLM,
    GOOGLE_AI_ULTRA_MODELS,
    MODEL_REGISTRY,
    ModelFamily,
    ModelProfile,
    ModelRegistryEntry,
    filter_models,
    model_for,
)
from meaisinfhoghlaim.models.registry import (
    CLASSICAL_OCR,
    MODEL_BACKEND,
    MODEL_CAPABILITY,
    TEXT_MODELS,
    VISION_MODELS,
    ClassicalOCRStack,
    ModelBackend,
    ModelCapability,
    ModelRegistry,
    ModelRole,
    OCRAwareSelection,
    OCRModel,
    all_classical_stacks,
    all_models,
    get_default_for_m4_max,
    get_optimal_for_m4,
    get_optimal_for_m4_id,
    select_ocr_backend,
    select_optimal_for_m4_max,
)
from meaisinfhoghlaim.models.routing import (
    ROUTING_TABLE,
    RoutingConfig,
    get_model_name,
    list_supported_routes,
    route_language,
)

from .routing import get_structured_client

OCR_MODELS = VISION_MODELS
VLM_MODELS = VISION_MODELS

__all__ = [
    "CLASSICAL_OCR",
    "FALLBACK_CHAIN_TEXT_LLM",
    "FALLBACK_CHAIN_VISION_LLM",
    "GOOGLE_AI_ULTRA_MODELS",
    "MODEL_BACKEND",
    "MODEL_CAPABILITY",
    "MODEL_REGISTRY",
    "ModelFamily",
    "ModelProfile",
    "ModelRegistryEntry",
    "OCR_MODELS",
    "ROUTING_TABLE",
    "RoutingConfig",
    "TEXT_MODELS",
    "VISION_MODELS",
    "VLM_MODELS",
    "ClassicalOCRStack",
    "ModelBackend",
    "ModelCapability",
    "ModelRegistry",
    "ModelRole",
    "OCRAwareSelection",
    "OCRModel",
    "all_classical_stacks",
    "all_models",
    "filter_models",
    "get_default_for_m4_max",
    "get_model_name",
    "get_optimal_for_m4",
    "get_optimal_for_m4_id",
    "get_structured_client",
    "list_supported_routes",
    "model_for",
    "route_language",
    "select_ocr_backend",
    "select_optimal_for_m4_max",
]
