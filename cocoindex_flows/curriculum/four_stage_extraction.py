"""4-stage Pydantic v2 -> CocoIndex 1.4 extraction & 768-d EmbeddingGemma 2 vector writer."""

from __future__ import annotations

import hashlib
from typing import Any

from .._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

try:
    from schemas_src import extractors as b

    _HAS_STRUCTURED_SCHEMAS = True
except ImportError:
    _HAS_STRUCTURED_SCHEMAS = False
    b = None  # type: ignore[assignment]


def _embed_for_row(chunk_text: str) -> list[float]:
    """Compute canonical 768-d `EmbeddingGemma2Embedder` document vector."""
    return EmbeddingGemma2Embedder(EmbedderConfig()).embed(chunk_text, role="document")


def _chunk_id(prefix: str, subject: str, filename: str | None, chunk_index: int, text: str) -> str:
    raw = f"{prefix}:{subject}:{filename or ''}:{chunk_index}:{text[:64]}"
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


async def lc_extract_chunk(
    chunk_text: str,
    subject: str,
    language: str = "EN",
    *,
    ncca_lo_code: str | None = None,
    filename: str | None = None,
    chunk_index: int = 0,
    target_table: Any | None = None,
) -> dict[str, Any]:
    """Extract an LC chunk via `b.ExtractCurriculumSyllabus` and embed via EmbeddingGemma 2."""
    if not _HAS_STRUCTURED_SCHEMAS:
        return {"error": "cianfhoghlaim-structured-output not installed"}

    try:
        result = b.ExtractCurriculumSyllabus(
            pdf_text=chunk_text,
            subject=subject,
            language=language,
        )
        extraction_payload = (
            result.model_dump() if hasattr(result, "model_dump") else str(result)
        )
        if target_table is not None:
            target_table.declare_row(
                row={
                    "chunk_id": _chunk_id("lc", subject, filename, chunk_index, chunk_text),
                    "subject": subject,
                    "language": language,
                    "ncca_lo_code": ncca_lo_code or "",
                    "text": chunk_text,
                    "extraction": str(extraction_payload),
                    "filename": filename or "",
                    "chunk_index": chunk_index,
                    "extraction_function": "ExtractCurriculumSyllabus",
                    "extraction_client": "Primary",
                    "embedding": _embed_for_row(chunk_text),
                }
            )
        return {
            "status": "ok",
            "extraction": extraction_payload,
            "ncca_lo_code": ncca_lo_code,
        }
    except Exception as exc:
        return {"error": str(exc), "ncca_lo_code": ncca_lo_code}


async def jc_extract_chunk(
    chunk_text: str,
    subject: str,
    language: str = "EN",
    *,
    ncca_lo_code: str | None = None,
    filename: str | None = None,
    chunk_index: int = 0,
    target_table: Any | None = None,
) -> dict[str, Any]:
    """Extract a JC chunk via `b.ExtractJuniorCycleCurriculum` and embed via EmbeddingGemma 2."""
    if not _HAS_STRUCTURED_SCHEMAS:
        return {"error": "cianfhoghlaim-structured-output not installed"}

    try:
        from schemas_src.types import JCSubjectSlug

        try:
            subject_arg: Any = JCSubjectSlug[subject.upper()]
        except KeyError:
            subject_arg = subject

        result = b.ExtractJuniorCycleCurriculum(
            pdf_text=chunk_text,
            subject=subject_arg,
            language=language,
        )
        extraction_payload = (
            result.model_dump() if hasattr(result, "model_dump") else str(result)
        )
        if target_table is not None:
            target_table.declare_row(
                row={
                    "chunk_id": _chunk_id("jc", subject, filename, chunk_index, chunk_text),
                    "subject": subject,
                    "language": language,
                    "ncca_lo_code": ncca_lo_code or "",
                    "text": chunk_text,
                    "extraction": str(extraction_payload),
                    "filename": filename or "",
                    "chunk_index": chunk_index,
                    "extraction_function": "ExtractJuniorCycleCurriculum",
                    "extraction_client": "Primary",
                    "embedding": _embed_for_row(chunk_text),
                }
            )
        return {
            "status": "ok",
            "extraction": extraction_payload,
            "ncca_lo_code": ncca_lo_code,
        }
    except Exception as exc:
        return {"error": str(exc), "ncca_lo_code": ncca_lo_code}


async def alevel_extract_chunk(
    chunk_text: str,
    subject: str,
    board: str = "AQA",
    language: str = "EN",
    *,
    ncca_lo_code: str | None = None,
    filename: str | None = None,
    chunk_index: int = 0,
    target_table: Any | None = None,
) -> dict[str, Any]:
    """Extract an A-Level chunk via `b.ExtractALevelCurriculumSyllabus` and embed via EmbeddingGemma 2."""
    if not _HAS_STRUCTURED_SCHEMAS:
        return {"error": "cianfhoghlaim-structured-output not installed"}

    try:
        from schemas_src.types import ALevelExamBoard, ALevelSubjectSlug

        try:
            subject_arg: Any = ALevelSubjectSlug[subject.upper()]
        except KeyError:
            subject_arg = subject
        try:
            board_arg: Any = ALevelExamBoard[board.upper()]
        except KeyError:
            board_arg = board

        result = b.ExtractALevelCurriculumSyllabus(
            pdf_text=chunk_text,
            subject=subject_arg,
            exam_board=board_arg,
        )
        extraction_payload = (
            result.model_dump() if hasattr(result, "model_dump") else str(result)
        )
        if target_table is not None:
            target_table.declare_row(
                row={
                    "chunk_id": _chunk_id(
                        f"alevel_{board.lower()}", subject, filename, chunk_index, chunk_text
                    ),
                    "subject": subject,
                    "board": board,
                    "language": language,
                    "ncca_lo_code": ncca_lo_code or "",
                    "text": chunk_text,
                    "extraction": str(extraction_payload),
                    "filename": filename or "",
                    "chunk_index": chunk_index,
                    "extraction_function": "ExtractALevelCurriculumSyllabus",
                    "extraction_client": "Primary",
                    "embedding": _embed_for_row(chunk_text),
                }
            )
        return {
            "status": "ok",
            "extraction": extraction_payload,
            "ncca_lo_code": ncca_lo_code,
        }
    except Exception as exc:
        return {"error": str(exc), "ncca_lo_code": ncca_lo_code}


async def gcse_extract_chunk(
    chunk_text: str,
    subject: str,
    board: str = "AQA",
    language: str = "EN",
    *,
    ncca_lo_code: str | None = None,
    filename: str | None = None,
    chunk_index: int = 0,
    target_table: Any | None = None,
) -> dict[str, Any]:
    """Extract a GCSE chunk via `b.ExtractGCSECurriculumSyllabus` and embed via EmbeddingGemma 2."""
    if not _HAS_STRUCTURED_SCHEMAS:
        return {"error": "cianfhoghlaim-structured-output not installed"}

    try:
        from schemas_src.types import GCSEExamBoard, GCSESubjectSlug

        try:
            subject_arg: Any = GCSESubjectSlug[subject.upper()]
        except KeyError:
            subject_arg = subject
        try:
            board_arg: Any = GCSEExamBoard[board.upper()]
        except KeyError:
            board_arg = board

        result = b.ExtractGCSECurriculumSyllabus(
            pdf_text=chunk_text,
            subject=subject_arg,
            board=board_arg,
        )
        extraction_payload = (
            result.model_dump() if hasattr(result, "model_dump") else str(result)
        )
        if target_table is not None:
            target_table.declare_row(
                row={
                    "chunk_id": _chunk_id(
                        f"gcse_{board.lower()}", subject, filename, chunk_index, chunk_text
                    ),
                    "subject": subject,
                    "board": board,
                    "language": language,
                    "ncca_lo_code": ncca_lo_code or "",
                    "text": chunk_text,
                    "extraction": str(extraction_payload),
                    "filename": filename or "",
                    "chunk_index": chunk_index,
                    "extraction_function": "ExtractGCSECurriculumSyllabus",
                    "extraction_client": "Primary",
                    "embedding": _embed_for_row(chunk_text),
                }
            )
        return {
            "status": "ok",
            "extraction": extraction_payload,
            "ncca_lo_code": ncca_lo_code,
        }
    except Exception as exc:
        return {"error": str(exc), "ncca_lo_code": ncca_lo_code}


STAGE_EXTRACTORS: dict[str, Any] = {
    "lc": lc_extract_chunk,
    "jc": jc_extract_chunk,
    "alevel": alevel_extract_chunk,
    "gcse": gcse_extract_chunk,
}


async def extract_chunk(
    stage: str,
    chunk_text: str,
    subject: str,
    **kwargs: Any,
) -> dict[str, Any]:
    """Dispatch to the canonical 4-stage extraction function."""
    extractor = STAGE_EXTRACTORS.get(stage.lower())
    if extractor is None:
        return {"error": f"Unknown stage: {stage}"}
    return await extractor(chunk_text, subject, **kwargs)


__all__ = [
    "STAGE_EXTRACTORS",
    "alevel_extract_chunk",
    "extract_chunk",
    "gcse_extract_chunk",
    "jc_extract_chunk",
    "lc_extract_chunk",
]
