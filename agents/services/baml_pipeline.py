"""BAML Extraction Pipeline Service (`agents.services.baml_pipeline`).

Wraps `baml_client` typed extractors (`ExtractCurriculumSyllabus`,
`ExtractExamPaperLayout`, `ExtractMarkingSchemeGuideline`, `ExtractCircular`,
`ExtractBilingualLearningOutcome`, etc.) for agent and Dagster resource calls.
"""
from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

try:
    from baml_client import b

    HAS_BAML_CLIENT = True
except ImportError:
    HAS_BAML_CLIENT = False
    b = None  # type: ignore[assignment]

LITELLM_BASE_URL = os.getenv("LITELLM_BASE_URL", "http://litellm:4000/v1")
LITELLM_MASTER_KEY = os.getenv("LITELLM_MASTER_KEY", "sk-1234")


class EnhancedBAMLExtractionPipeline:
    """Wraps compiled `baml_client` functions with schema-safe dispatch."""

    def __init__(
        self,
        subject: str = "",
        cycle: str = "senior_cycle",
        language: str = "en",
        max_retries: int = 2,
    ) -> None:
        self.subject = subject
        self.cycle = cycle
        self.language = language
        self.max_retries = max_retries
        if not HAS_BAML_CLIENT or b is None:
            raise RuntimeError(
                "baml_client not generated. Run `mise run baml:generate` from repo root."
            )

    def extract_curriculum_specification(
        self,
        document_text: str,
        subject: str | None = None,
        cycle: str | None = None,
        language: str | None = None,
    ) -> Any:
        subj = subject or self.subject
        cyc = cycle or self.cycle
        lang = language or self.language
        if hasattr(b, "ExtractCurriculumSpecification"):
            return b.ExtractCurriculumSpecification(
                document_text=document_text,
                subject=subj,
                cycle=cyc,
                language=lang,
            )
        return b.ExtractCurriculumSyllabus(text=document_text, subject=subj)

    def extract_exam_paper(
        self,
        document_text: str,
        subject: str,
        year: int,
        level: str,
        paper_number: int = 1,
    ) -> Any:
        if hasattr(b, "ExtractExamPaperStructure"):
            return b.ExtractExamPaperStructure(
                document_text=document_text,
                subject=subject,
                year=year,
                level=level,
                paper_number=paper_number,
            )
        return b.ExtractExamPaperLayout(
            text=document_text,
            subject=subject,
            year=year,
            level=level,
        )

    def extract_marking_scheme(
        self,
        document_text: str,
        subject: str,
        year: int,
        level: str,
    ) -> Any:
        if hasattr(b, "ExtractMarkingScheme"):
            return b.ExtractMarkingScheme(
                document_text=document_text,
                subject=subject,
                year=year,
                level=level,
            )
        return b.ExtractMarkingSchemeGuideline(
            text=document_text,
            subject=subject,
            year=year,
            level=level,
        )

    def extract_examiner_report(
        self,
        document_text: str,
        subject: str,
        year: int,
        level: str,
    ) -> Any:
        if hasattr(b, "ExtractExaminerReportInsights"):
            return b.ExtractExaminerReportInsights(
                document_text=document_text,
                subject=subject,
                year=year,
                level=level,
            )
        return b.ExtractMarkingSchemeGuideline(
            text=document_text,
            subject=subject,
            year=year,
            level=level,
        )

    def extract_image_prompt(
        self,
        outcome_text: str,
        subject: str,
        cycle: str = "senior_cycle",
        purpose: str = "STUDY_CARD",
    ) -> Any:
        from baml_client.types import ImagePurpose  # type: ignore[attr-defined]

        return b.ExtractImagePrompt(
            outcome_text=outcome_text,
            subject=subject,
            cycle=cycle,
            purpose=ImagePurpose(purpose),
        )

    def build_fibo_config(self, spec: Any, outcome_id: str, syllabus_path: str) -> Any:
        return b.BuildFIBOConfig(
            spec=spec,
            outcome_id=outcome_id,
            syllabus_path=syllabus_path,
        )

    def process_document(self, doc_text: str, context: dict[str, Any]) -> dict[str, Any]:
        spec = self.extract_curriculum_specification(
            document_text=doc_text,
            subject=context.get("subject", self.subject),
            cycle=context.get("cycle", self.cycle),
            language=context.get("language", self.language),
        )
        if hasattr(spec, "model_dump"):
            return dict(spec.model_dump())
        if hasattr(spec, "dict"):
            return dict(spec.dict())
        return {"result": spec}


__all__ = [
    "HAS_BAML_CLIENT",
    "LITELLM_BASE_URL",
    "LITELLM_MASTER_KEY",
    "EnhancedBAMLExtractionPipeline",
]
