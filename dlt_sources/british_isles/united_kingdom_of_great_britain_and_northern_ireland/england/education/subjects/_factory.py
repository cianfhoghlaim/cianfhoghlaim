"""27 per-subject England DLT sources (BIEP v2).

Per the 2026-07-21-biep-v2-england-aqa-ocr-structured-pipeline-v1 change.

3 awarding bodies (AQA, OCR, Edexcel) x 9 priority subjects
(mathematics, english_language, english_literature, chemistry,
biology, physics, computer_science, history, geography) = 27 sources.

Each source emits rows tagged with:
- `country_code = "england"`
- `jurisdiction = "england"`
- `exam_board ∈ {aqa, ocr, edexcel}`
- `qualification_level ∈ {gcse, a_level}`
- `source_id = "british_isles.england.education.{board}_{subject}"`

The destination DuckLake namespace is:
    cianfhoghlaim.education.british_isles.england.<board>.<subject>.<qualification_level>
"""
from __future__ import annotations

import hashlib
import os
import re
from datetime import UTC, datetime
from pathlib import Path

import dlt
import structlog

logger = structlog.get_logger(__name__)

EXAM_BOARDS: tuple[str, ...] = ("aqa", "ocr", "edexcel")
PRIORITY_SUBJECTS: tuple[str, ...] = (
    "mathematics",
    "english_language",
    "english_literature",
    "chemistry",
    "biology",
    "physics",
    "computer_science",
    "history",
    "geography",
)
QUALIFICATION_LEVELS: tuple[str, ...] = ("gcse", "a_level")

from dlt_sources.british_isles._cross.jurisdiction_pipeline_base import DOWNLOADS_BI_ROOT

ENGLAND_CACHE_ROOT = DOWNLOADS_BI_ROOT / "england"


def list_england_source_ids() -> list[str]:
    """Return the canonical 27 England source IDs (board x subject)."""
    return [
        f"british_isles.england.education.{board}_{subject}"
        for board in EXAM_BOARDS
        for subject in PRIORITY_SUBJECTS
    ]


def _file_hash(path: Path) -> str:
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha.update(chunk)
    return sha.hexdigest()


def _pdf_text_stub(path: Path) -> str:
    return f"[PDF_TEXT_STUB] file={path.name} size={path.stat().st_size}"


def _extract_england_pdf_text(path: Path) -> str:
    """Extract PDF text via canonical PyMuPDF extractor, falling back cleanly."""
    try:
        from dlt_sources.british_isles.republic_of_ireland.education._pdf_text import (
            extract_pdf_text,
        )

        return extract_pdf_text(path)
    except Exception:
        return _pdf_text_stub(path)


def build_england_subject_source(
    exam_board: str,
    subject: str,
    qualification_level: str,
    cache_dir: Path | None = None,
    use_structured: bool = False,
):
    """Build a DLT source for one (board, subject, qualification_level) triple.

    Parameters
    ----------
    exam_board : str
        One of `{"aqa", "ocr", "edexcel"}`.
    subject : str
        One of the 9 priority subjects (`PRIORITY_SUBJECTS`).
    qualification_level : str
        One of `{"gcse", "a_level"}`.
    cache_dir : Path | None
        Override the default cache dir.

    Returns
    -------
    dlt.Source
        A DLT source with 2 resources:
        - `eng_<board>_<subject>_qualifications` — per-PDF qualification rows
        - `eng_<board>_<subject>_metadata` — per-(board, subject) metadata row
    """
    if exam_board not in EXAM_BOARDS:
        raise ValueError(
            f"Unknown exam board '{exam_board}'. Must be one of {EXAM_BOARDS}."
        )
    if subject not in PRIORITY_SUBJECTS:
        raise ValueError(
            f"Unknown subject '{subject}'. Must be one of {PRIORITY_SUBJECTS}."
        )
    if qualification_level not in QUALIFICATION_LEVELS:
        raise ValueError(
            f"Unknown qualification level '{qualification_level}'. "
            f"Must be one of {QUALIFICATION_LEVELS}."
        )

    if cache_dir is not None:
        candidate_dirs = [cache_dir]
    else:
        candidate_dirs = [
            ENGLAND_CACHE_ROOT / qualification_level / exam_board / subject,
            ENGLAND_CACHE_ROOT / qualification_level / subject,
            ENGLAND_CACHE_ROOT / exam_board / subject / qualification_level,
        ]
    effective_cache_dir = next((d for d in candidate_dirs if d.exists()), candidate_dirs[0])
    source_id = (
        f"british_isles.england.education."
        f"{exam_board}_{subject}_{qualification_level.replace('_', '')}"
    )

    @dlt.resource(
        name=f"eng_{exam_board}_{subject}_{qualification_level}_qualifications",
        write_disposition="merge",
        primary_key=["content_hash"],
    )
    def eng_qualifications():
        if not effective_cache_dir.exists():
            logger.warning(
                "england_cache_dir_missing",
                exam_board=exam_board,
                subject=subject,
                qualification_level=qualification_level,
                path=str(effective_cache_dir),
            )
            return
        for pdf_path in sorted(effective_cache_dir.glob("*.pdf")):
            content_hash = _file_hash(pdf_path)
            m = re.search(r"(20\d{2}|19\d{2})", pdf_path.name)
            spec_year = int(m.group(1)) if m else None
            pdf_text = _extract_england_pdf_text(pdf_path)
            structured_payload = None
            if use_structured and pdf_text and not pdf_text.startswith("[PDF_TEXT_STUB]"):
                try:
                    from schemas_src import extractors as b

                    extracted = b.ExtractEnglandSubjectSpec(
                        pdf_text=pdf_text[:24000],
                        subject_slug=subject,
                        stage=qualification_level.upper(),
                        source_url=str(pdf_path),
                    )
                    structured_payload = (
                        extracted.model_dump()
                        if hasattr(extracted, "model_dump")
                        else str(extracted)
                    )
                except Exception as exc:
                    logger.warning(
                        "england_structured_extract_failed",
                        file=pdf_path.name,
                        error=str(exc),
                    )
            row = {
                "source_id": source_id,
                "exam_board": exam_board,
                "subject": subject,
                "qualification_level": qualification_level,
                "language": "en",
                "filename": pdf_path.name,
                "file_path": str(pdf_path),
                "file_size_bytes": pdf_path.stat().st_size,
                "content_hash": content_hash,
                "pdf_text": pdf_text,
                "specification_year": spec_year,
                "ingested_at": datetime.now(UTC).isoformat(),
                "country_code": "england",
                "jurisdiction": "england",
                "education_stage": qualification_level,
                "namespace": (
                    "cianfhoghlaim.education.british_isles.england."
                    f"{exam_board}.{subject}.{qualification_level}"
                ),
            }
            if structured_payload is not None:
                row["structured_extraction"] = structured_payload
            yield row

    @dlt.resource(
        name=f"eng_{exam_board}_{subject}_{qualification_level}_metadata",
        write_disposition="merge",
        primary_key=["exam_board", "subject", "qualification_level"],
    )
    def eng_metadata():
        yield {
            "source_id": source_id,
            "exam_board": exam_board,
            "subject": subject,
            "qualification_level": qualification_level,
            "country_code": "england",
            "jurisdiction": "england",
            "namespace": (
                "cianfhoghlaim.education.british_isles.england."
                f"{exam_board}.{subject}.{qualification_level}"
            ),
            "uses_local_scrapes": os.getenv("USE_LOCAL_SCRAPES", "true").lower() == "true",
            "first_ingested_at": datetime.now(UTC).isoformat(),
        }

    return eng_qualifications, eng_metadata


# Generate the 27 board x subject factories at import time.
# The 54 = 27 boards x 2 qualification levels is the full surface.
__all__: list[str] = []
for _board in EXAM_BOARDS:
    for _subject in PRIORITY_SUBJECTS:
        for _qualification_level in QUALIFICATION_LEVELS:
            _name = f"{_board}_{_subject}_{_qualification_level.replace('_', '')}_source"

            def _make(
                b: str = _board,
                s: str = _subject,
                ql: str = _qualification_level,
            ):
                return build_england_subject_source(b, s, ql)

            globals()[_name] = _make
            __all__.append(_name)
