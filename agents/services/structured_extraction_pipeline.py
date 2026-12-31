"""Structured Extraction Pipeline Service (`agents.services.structured_extraction_pipeline`).

Wraps registered `@structured_extractor` callables in `schemas_src.extractors`
(`ExtractCurriculumSyllabus`, `ExtractExamPaperLayout`,
`ExtractMarkingSchemeGuideline`, `ExtractCircular`, `ExtractImagePrompt`,
`BuildFIBOConfig`, etc.) for agent and Dagster resource dispatch.
"""
from __future__ import annotations

import logging
import os
from typing import Any

from cianfhoghlaim.structured_output import EXTRACTORS

logger = logging.getLogger(__name__)

try:
    from schemas_src import extractors as _extractors

    HAS_STRUCTURED_EXTRACTORS = True
except ImportError:
    HAS_STRUCTURED_EXTRACTORS = False
    _extractors = None  # type: ignore[assignment]

LITELLM_BASE_URL = os.getenv("LITELLM_BASE_URL", "http://litellm:4000/v1")
LITELLM_MASTER_KEY = os.getenv("LITELLM_MASTER_KEY", "sk-1234")


class EnhancedStructuredExtractionPipeline:
    """Wraps registered `@structured_extractor` callables with schema-safe dispatch."""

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
        if not HAS_STRUCTURED_EXTRACTORS or _extractors is None:
            raise RuntimeError(
                "schemas_src.extractors is unavailable; ensure cianfhoghlaim-structured-output is installed."
            )

    def _resolve(self, *names: str) -> Any:
        for name in names:
            if not name:
                continue
            ext = EXTRACTORS.get(name) or getattr(_extractors, name, None)
            if ext is not None:
                return ext
        raise KeyError(f"No structured extractor registered for {names!r}")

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
        if EXTRACTORS.get("ExtractCurriculumSpecification") or hasattr(
            _extractors, "ExtractCurriculumSpecification"
        ):
            fn = self._resolve("ExtractCurriculumSpecification")
            return fn(
                document_text=document_text,
                subject=subj,
                cycle=cyc,
                language=lang,
            )
        fn = self._resolve("ExtractCurriculumSyllabus")
        return fn(text=document_text, subject=subj)

    def extract_exam_paper(
        self,
        document_text: str,
        subject: str,
        year: int,
        level: str,
        paper_number: int = 1,
    ) -> Any:
        if EXTRACTORS.get("ExtractExamPaperStructure") or hasattr(
            _extractors, "ExtractExamPaperStructure"
        ):
            fn = self._resolve("ExtractExamPaperStructure")
            return fn(
                document_text=document_text,
                subject=subject,
                year=year,
                level=level,
                paper_number=paper_number,
            )
        fn = self._resolve("ExtractExamPaperLayout")
        return fn(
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
        if EXTRACTORS.get("ExtractMarkingScheme") or hasattr(_extractors, "ExtractMarkingScheme"):
            fn = self._resolve("ExtractMarkingScheme")
            return fn(
                document_text=document_text,
                subject=subject,
                year=year,
                level=level,
            )
        fn = self._resolve("ExtractMarkingSchemeGuideline")
        return fn(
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
        if EXTRACTORS.get("ExtractExaminerReportInsights") or hasattr(
            _extractors, "ExtractExaminerReportInsights"
        ):
            fn = self._resolve("ExtractExaminerReportInsights")
            return fn(
                document_text=document_text,
                subject=subject,
                year=year,
                level=level,
            )
        fn = self._resolve("ExtractMarkingSchemeGuideline")
        return fn(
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
        from schemas_src.types import ImagePurpose  # type: ignore[attr-defined]

        fn = self._resolve("ExtractImagePrompt")
        return fn(
            outcome_text=outcome_text,
            subject=subject,
            cycle=cycle,
            purpose=ImagePurpose(purpose),
        )

    def build_fibo_config(self, spec: Any, outcome_id: str, syllabus_path: str) -> Any:
        fn = self._resolve("BuildFIBOConfig")
        return fn(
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
        if isinstance(spec, dict):
            return dict(spec)
        return {"result": spec}


__all__ = [
    "HAS_STRUCTURED_EXTRACTORS",
    "LITELLM_BASE_URL",
    "LITELLM_MASTER_KEY",
    "EnhancedStructuredExtractionPipeline",
]
