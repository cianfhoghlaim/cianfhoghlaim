"""Human-in-the-Loop RAG State Models (`agents.services.hitl_state`)."""
from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ApprovalContext(StrEnum):
    """Context types for HITL approval workflow."""

    CONTENT_CURATION = "content_curation"
    EXAM_VALIDATION = "exam_validation"
    TRANSLATION_REVIEW = "translation_review"
    GENERAL = "general"


class RetrievedChunk(BaseModel):
    """A chunk retrieved from the curriculum knowledge base."""

    chunk_id: str = Field(description="Unique identifier for the chunk")
    document_id: str = Field(description="ID of the source document")
    content: str = Field(description="The actual text content of the chunk")
    similarity: float = Field(description="Similarity score to the query (0-1)")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    document_title: str = Field(description="Title of the source document")
    document_source: str = Field(description="Source/path of the document")
    chunk_index: int = Field(default=1, description="1-based index of this chunk within its document")
    approved: bool = Field(default=False, description="Whether this chunk has been approved")
    subject: str | None = Field(default=None, description="Subject area")
    level: str | None = Field(default=None, description="Education level")
    strand: str | None = Field(default=None, description="Curriculum strand")
    language: str = Field(default="en", description="Content language (en, ga)")


class LearningOutcome(BaseModel):
    """A learning outcome extracted from curriculum content."""

    outcome_id: str = Field(description="Unique identifier")
    text_en: str = Field(description="English text")
    text_ga: str | None = Field(default=None, description="Irish translation")
    subject: str = Field(description="Subject area")
    strand: str = Field(description="Curriculum strand")
    strand_unit: str | None = Field(default=None, description="Strand unit")
    level: str = Field(description="Education level")
    approved: bool = Field(default=False, description="Human-approved status")
    source_chunk_id: str | None = Field(default=None, description="Source chunk ID for provenance")


class ExamAnswer(BaseModel):
    """An exam answer with marking scheme alignment."""

    question_id: str = Field(description="Question identifier")
    question_text: str = Field(description="The exam question")
    answer_text: str = Field(description="AI-generated or retrieved answer")
    marking_scheme: str | None = Field(default=None, description="Official marking scheme")
    alignment_score: float = Field(default=0.0, description="Alignment with marking scheme (0-1)")
    source_chunks: list[str] = Field(default_factory=list, description="Source chunk IDs used")
    approved: bool = Field(default=False, description="Teacher-approved status")
    feedback: str | None = Field(default=None, description="Teacher feedback")


class SearchQuery(BaseModel):
    """Model for a search query with metadata."""

    query: str = Field(description="The search query text")
    timestamp: str = Field(description="ISO timestamp when the query was made")
    match_count: int = Field(default=10, description="Number of results requested")
    search_type: str = Field(default="semantic", description="Type of search")
    filters: dict[str, Any] = Field(default_factory=dict, description="Applied filters")


class SearchConfig(BaseModel):
    """User-configurable search parameters."""

    similarity_threshold: float = Field(default=0.5, description="Minimum similarity score (0-1)")
    max_results: int = Field(default=10, description="Maximum number of results")
    search_type: str = Field(default="hybrid", description="Search type")
    include_subjects: list[str] = Field(default_factory=list, description="Filter subjects")
    include_levels: list[str] = Field(default_factory=list, description="Filter education levels")
    language: str = Field(default="both", description="Content language filter")


class OideachasHITLState(BaseModel):
    """Shared state between Cianfhoghlaim HITL agent and frontend via AG-UI."""

    retrieved_chunks: list[RetrievedChunk] = Field(default_factory=list)
    current_query: SearchQuery | None = Field(default=None)
    search_history: list[SearchQuery] = Field(default_factory=list)
    learning_outcomes: list[LearningOutcome] = Field(default_factory=list)
    exam_answers: list[ExamAnswer] = Field(default_factory=list)
    total_chunks_in_kb: int = Field(default=0)
    knowledge_base_status: str = Field(default="ready")
    approved_chunk_ids: list[str] = Field(default_factory=list)
    approved_outcome_ids: list[str] = Field(default_factory=list)
    approved_answer_ids: list[str] = Field(default_factory=list)
    awaiting_approval: bool = Field(default=False)
    approval_context: ApprovalContext = Field(default=ApprovalContext.GENERAL)
    search_config: SearchConfig = Field(default_factory=SearchConfig)
    is_searching: bool = Field(default=False)
    is_synthesizing: bool = Field(default=False)
    is_extracting: bool = Field(default=False)
    error_message: str | None = Field(default=None)
    session_id: str | None = Field(default=None)
    user_role: str = Field(default="teacher")


class HITLResponse(BaseModel):
    """Response from HITL approval action."""

    approved: bool = Field(description="Whether the content was approved")
    approved_ids: list[str] = Field(default_factory=list)
    rejected_ids: list[str] = Field(default_factory=list)
    feedback: str | None = Field(default=None)
    context: ApprovalContext = Field(default=ApprovalContext.GENERAL)


def create_content_curation_state() -> OideachasHITLState:
    return OideachasHITLState(
        approval_context=ApprovalContext.CONTENT_CURATION,
        search_config=SearchConfig(search_type="hybrid", max_results=20),
    )


def create_exam_validation_state() -> OideachasHITLState:
    return OideachasHITLState(
        approval_context=ApprovalContext.EXAM_VALIDATION,
        search_config=SearchConfig(search_type="semantic", similarity_threshold=0.7, max_results=5),
    )


def create_translation_review_state() -> OideachasHITLState:
    return OideachasHITLState(
        approval_context=ApprovalContext.TRANSLATION_REVIEW,
        search_config=SearchConfig(language="both", max_results=10),
    )


__all__ = [
    "ApprovalContext",
    "ExamAnswer",
    "HITLResponse",
    "LearningOutcome",
    "OideachasHITLState",
    "RetrievedChunk",
    "SearchConfig",
    "SearchQuery",
    "create_content_curation_state",
    "create_exam_validation_state",
    "create_translation_review_state",
]
