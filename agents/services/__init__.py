"""Shared domain services for the Cianfhoghlaim agent fleet (`agents.services`)."""
from __future__ import annotations

from .baml_pipeline import HAS_BAML_CLIENT, EnhancedBAMLExtractionPipeline
from .gateway import (
    GatewayConfig,
    gateway_config,
    select_model_for_task,
    setup_observability,
)
from .hitl_state import (
    ApprovalContext,
    ExamAnswer,
    HITLResponse,
    LearningOutcome,
    OideachasHITLState,
    RetrievedChunk,
    SearchConfig,
    SearchQuery,
)
from .image_generation import (
    ArtworkStyle,
    GeneratedImage,
    ImageGenerationService,
    ImageGenerator,
    ImageSize,
    generate_artwork,
)
from .translation import (
    CelticLanguage,
    CelticTranslator,
    CurriculumTranslationPipeline,
    MultilingualTranslation,
    TranslationResult,
    assess_translation_quality,
)
from .vision import (
    ArtStyle,
    ArtworkAnalysis,
    MoodCategory,
    StyleAnalysis,
    VisionService,
    analyze_artwork,
)

__all__ = [
    "HAS_BAML_CLIENT",
    "ApprovalContext",
    "ArtStyle",
    "ArtworkAnalysis",
    "ArtworkStyle",
    "CelticLanguage",
    "CelticTranslator",
    "CurriculumTranslationPipeline",
    "EnhancedBAMLExtractionPipeline",
    "ExamAnswer",
    "GatewayConfig",
    "GeneratedImage",
    "HITLResponse",
    "ImageGenerationService",
    "ImageGenerator",
    "ImageSize",
    "LearningOutcome",
    "MoodCategory",
    "MultilingualTranslation",
    "OideachasHITLState",
    "RetrievedChunk",
    "SearchConfig",
    "SearchQuery",
    "StyleAnalysis",
    "TranslationResult",
    "VisionService",
    "analyze_artwork",
    "assess_translation_quality",
    "gateway_config",
    "generate_artwork",
    "select_model_for_task",
    "setup_observability",
]
