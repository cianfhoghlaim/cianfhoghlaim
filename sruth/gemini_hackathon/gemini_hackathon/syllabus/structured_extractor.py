"""gemini_hackathon.syllabus.structured_extractor — Pydantic v2 structured syllabus extraction."""

from __future__ import annotations

import logging
import time
from typing import Any

from .extractor import (
    ExtractedSyllabus,
    ExtractionMethod,
    SyllabusExtractionError,
)

logger = logging.getLogger(__name__)


class StructuredSyllabusExtractor:
    """Structured-output syllabus extractor (`schemas_src.extractors`)."""

    method: ExtractionMethod = ExtractionMethod.STRUCTURED

    def extract(
        self,
        *,
        subject: str,
        level: str = "scoil_sinsearach",
        language: str = "EN",
        source_pdf_path: str | None = None,
        source_pdf_url: str | None = None,
    ) -> ExtractedSyllabus:
        started = time.monotonic()
        try:
            from schemas_src import extractors as ext_mod  # type: ignore
        except ImportError as exc:
            raise SyllabusExtractionError(
                f"schemas_src.extractors not installed: {exc}."
            ) from exc

        pdf_text = _read_source_text(source_pdf_path=source_pdf_path, source_pdf_url=source_pdf_url)

        per_subject_fn = _per_subject_extractor_fn(subject=subject)
        if per_subject_fn is not None:
            logger.info("structured_extractor: using per-subject extractor for subject=%s", subject)
            try:
                if subject == "gaeilge":
                    doc = per_subject_fn(pdf_text_ga=pdf_text, pdf_text_en=None)
                else:
                    doc = per_subject_fn(pdf_text=pdf_text, language=language)
            except Exception as exc:
                logger.warning(
                    "structured_extractor: per-subject extractor failed (%s); falling back to canonical",
                    exc,
                )
                doc = ext_mod.ExtractCurriculumSyllabus(
                    pdf_text=pdf_text,
                    subject=subject,
                    language=language,
                )
        else:
            logger.info("structured_extractor: using canonical LC6 extractor for subject=%s", subject)
            doc = ext_mod.ExtractCurriculumSyllabus(
                pdf_text=pdf_text,
                subject=subject,
                language=language,
            )

        latency_ms = int((time.monotonic() - started) * 1000)
        return _structured_to_extracted(
            doc,
            extraction_method=ExtractionMethod.STRUCTURED,
            latency_ms=latency_ms,
        )


def _per_subject_extractor_fn(*, subject: str):
    """Return the per-subject structured extractor for the given subject, or None."""
    try:
        from schemas_src import extractors as ext_mod  # type: ignore
    except ImportError:
        return None
    mapping = {
        "gaeilge": "ExtractGaeilgeSyllabus",
        "english": "ExtractEnglishSyllabus",
        "chemistry": "ExtractChemistrySyllabus",
        "geography": "ExtractGeographySyllabus",
        "physics": "ExtractPhysicsSyllabus",
        "biology": "ExtractBiologySyllabus",
        "computer_science": "ExtractComputerScienceSyllabus",
        "mathematics": "ExtractMathsSyllabus",
    }
    fn_name = mapping.get(subject, f"Extract{subject.capitalize().replace('_', '')}Syllabus")
    return getattr(ext_mod, fn_name, None)


def _read_source_text(*, source_pdf_path: str | None, source_pdf_url: str | None) -> str:
    if source_pdf_path:
        try:
            from pypdf import PdfReader  # type: ignore
        except ImportError:
            return f"[stub text — pypdf not installed; would read {source_pdf_path}]"
        try:
            reader = PdfReader(source_pdf_path)
            return "\n\n".join(p.extract_text() or "" for p in reader.pages)
        except Exception as exc:
            logger.warning("structured_extractor: pypdf read failed (%s)", exc)
            return f"[stub text — pypdf read failed for {source_pdf_path}]"
    if source_pdf_url:
        try:
            import io

            import httpx  # type: ignore
            from pypdf import PdfReader  # type: ignore
        except ImportError:
            return f"[stub text — httpx/pypdf not installed; would fetch {source_pdf_url}]"
        try:
            r = httpx.get(source_pdf_url, timeout=30.0)
            r.raise_for_status()
            reader = PdfReader(io.BytesIO(r.content))
            return "\n\n".join(p.extract_text() or "" for p in reader.pages)
        except Exception as exc:
            logger.warning("structured_extractor: URL fetch failed (%s)", exc)
            return f"[stub text — fetch failed for {source_pdf_url}]"
    return "[stub text — no source_pdf_path or source_pdf_url provided]"


def _structured_to_extracted(
    doc: Any, *, extraction_method: ExtractionMethod, latency_ms: int
) -> ExtractedSyllabus:
    if hasattr(doc, "model_dump"):
        d = doc.model_dump()
    elif isinstance(doc, dict):
        d = doc
    else:
        d = vars(doc)

    return ExtractedSyllabus(
        subject=str(d.get("subject", "")),
        language=str(d.get("language", "EN")),
        module_topics=d.get("module_topics", []) or [],
        total_learning_outcomes=int(d.get("total_learning_outcomes", 0) or 0),
        cross_curricular=list(d.get("cross_curricular", []) or []),
        assessment_objectives=list(d.get("assessment_objectives", []) or []),
        prescribed_texts=d.get("prescribed_texts", []) or [],
        formulas=d.get("formulas", []) or [],
        extraction_method=extraction_method,
        extraction_latency_ms=latency_ms,
        extraction_confidence=0.95,
    )


__all__ = ["StructuredSyllabusExtractor"]
