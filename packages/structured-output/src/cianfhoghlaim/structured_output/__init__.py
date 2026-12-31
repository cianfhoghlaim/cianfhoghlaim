"""`cianfhoghlaim.structured_output` — Pydantic v2 + google-genai + OpenAI strict json_schema + HF Transformers runtime."""
from __future__ import annotations

from .base import (
    AudioInput,
    BinaryMediaInput,
    Checked,
    CheckResult,
    ImageInput,
    PdfInput,
    StructuredEnum,
    StructuredModel,
    all_succeeded,
    get_checks,
)
from .collector import ExtractionCallRecord, ExtractionCollector, ExtractionUsage
from .dynamic_schema import DynamicClassBuilder, DynamicSchemaBuilder
from .hf_response_parser import (
    HFTransformersStructuredBackend,
    ParsedChatResponse,
    ParsedModelOutput,
    RegionKind,
    RegionPhase,
    StreamingResponseRegionParser,
    StreamRegionEvent,
    extract_json_payload,
    parse_chat_response,
    validate_structured_json,
)
from .registry_and_runner import (
    EXTRACTORS,
    ClientEndpointSpec,
    ExtractorCallable,
    StructuredClientRegistry,
    structured_extractor,
)

__all__ = [
    "EXTRACTORS",
    "AudioInput",
    "BinaryMediaInput",
    "CheckResult",
    "Checked",
    "ClientEndpointSpec",
    "DynamicClassBuilder",
    "DynamicSchemaBuilder",
    "ExtractionCallRecord",
    "ExtractionCollector",
    "ExtractionUsage",
    "ExtractorCallable",
    "HFTransformersStructuredBackend",
    "ImageInput",
    "ParsedChatResponse",
    "ParsedModelOutput",
    "PdfInput",
    "RegionKind",
    "RegionPhase",
    "StreamRegionEvent",
    "StreamingResponseRegionParser",
    "StructuredClientRegistry",
    "StructuredEnum",
    "StructuredModel",
    "all_succeeded",
    "extract_json_payload",
    "get_checks",
    "parse_chat_response",
    "structured_extractor",
    "validate_structured_json",
]
