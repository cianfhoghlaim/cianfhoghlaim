"""gemini_hackathon.syllabus — the syllabus extraction pipeline (Phase 5)."""

from .comparison import SyllabusComparison, run_extraction_comparison
from .extractor import (
    ExtractedSyllabus,
    ExtractionMethod,
    SyllabusExtractionError,
    SyllabusExtractor,
)
from .per_topic_schema import (
    ASSET_REQUEST_BY_SUBJECT,
    CurriculumConcept,
    build_curriculum_concepts,
    to_asset_request,
)
from .rubric import (
    ExtractionRubric,
    compute_jaccard,
    compute_lo_coverage,
    compute_pydantic_conformance,
    llm_judge_score,
)
from .storage import (
    SYLLABUS_RESULTS_PATH,
    write_extraction_to_duckdb,
    write_extraction_to_jsonl,
)
from .structured_extractor import StructuredSyllabusExtractor
from .vlm_extractor import (
    GeminiFlashVLMSyllabusExtractor,
    Gemma4E4BVLMSyllabusExtractor,
    PaliGemma2VLMSyllabusExtractor,
)

__all__ = [
    "ASSET_REQUEST_BY_SUBJECT",
    "SYLLABUS_RESULTS_PATH",
    "CurriculumConcept",
    "ExtractedSyllabus",
    "ExtractionMethod",
    "ExtractionRubric",
    "GeminiFlashVLMSyllabusExtractor",
    "Gemma4E4BVLMSyllabusExtractor",
    "PaliGemma2VLMSyllabusExtractor",
    "StructuredSyllabusExtractor",
    "SyllabusComparison",
    "SyllabusExtractionError",
    "SyllabusExtractor",
    "build_curriculum_concepts",
    "compute_jaccard",
    "compute_lo_coverage",
    "compute_pydantic_conformance",
    "llm_judge_score",
    "run_extraction_comparison",
    "to_asset_request",
    "write_extraction_to_duckdb",
    "write_extraction_to_jsonl",
]
