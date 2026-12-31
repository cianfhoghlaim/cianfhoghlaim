"""Shared structured-extractor helpers for the 5 per-jurisdiction Dagster orchestrators.

Invokes the canonical `schemas_src.extractors.Extract<Jurisdiction>SubjectSpec`
callables (`ExtractEnglandSubjectSpec`, `ExtractWalesSubjectSpec`,
`ExtractScotlandSubjectSpec`, `ExtractNorthernIrelandSubjectSpec`,
`ExtractIsleOfManSubjectSpec`) and materialises validated specs into Convex.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

try:
    from schemas_src import extractors as _extractors

    STRUCTURED_EXTRACTORS_AVAILABLE = True
except ImportError:
    STRUCTURED_EXTRACTORS_AVAILABLE = False
    _extractors = None  # type: ignore[assignment]

try:
    from pypdf import PdfReader  # type: ignore[import-not-found]

    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False
    PdfReader = None  # type: ignore[assignment,misc]

JURISDICTION_EXTRACTOR_FUNCTIONS: dict[str, str] = {
    "england": "ExtractEnglandSubjectSpec",
    "wales": "ExtractWalesSubjectSpec",
    "scotland": "ExtractScotlandSubjectSpec",
    "northern_ireland": "ExtractNorthernIrelandSubjectSpec",
    "isle_of_man": "ExtractIsleOfManSubjectSpec",
}

JURISDICTION_CONVEX_TABLES: dict[str, str] = {
    "england": "england_subject_specs",
    "wales": "wales_subject_specs",
    "scotland": "scotland_subject_specs",
    "northern_ireland": "northern_ireland_subject_specs",
    "isle_of_man": "isle_of_man_subject_specs",
}


def read_pdf_text(pdf_path: str | os.PathLike[str]) -> str:
    """Extract raw text from a PDF on disk via `pypdf`."""
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"canonical PDF not found: {path}")
    if not PYPDF_AVAILABLE or PdfReader is None:
        raise RuntimeError("pypdf is not installed — cannot read PDF")
    reader = PdfReader(str(path))
    chunks: list[str] = []
    for page in reader.pages:
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        if text:
            chunks.append(text)
    return "\n\n".join(chunks)


JURISDICTION_EXTRACTOR_FALLBACKS: dict[str, tuple[str, ...]] = {
    "northern_ireland": (
        "ExtractNorthernIrelandSubjectSpec",
        "ExtractCCEASyllabus",
        "ExtractNIKS3Curriculum",
        "ExtractNorthernIrelandEducationDocument",
    ),
    "republic_of_ireland": (
        "ExtractCurriculumSyllabus",
        "ExtractLC6Syllabus",
        "ExtractIrelandJCSyllabus",
    ),
    "ireland": (
        "ExtractCurriculumSyllabus",
        "ExtractLC6Syllabus",
        "ExtractIrelandJCSyllabus",
    ),
}


def get_jurisdiction_extractor_fn(jurisdiction: str) -> Any:
    """Return canonical structured extraction callable for a jurisdiction (with NI CCEA & ROI NCCA fallbacks)."""
    jur_key = jurisdiction.lower()
    candidates = list(JURISDICTION_EXTRACTOR_FALLBACKS.get(jur_key, ()))
    primary = JURISDICTION_EXTRACTOR_FUNCTIONS.get(jur_key)
    if primary and primary not in candidates:
        candidates.insert(0, primary)
    if not candidates:
        raise ValueError(f"unknown jurisdiction: {jurisdiction!r}")
    if not STRUCTURED_EXTRACTORS_AVAILABLE or _extractors is None:
        logger.warning(
            "get_jurisdiction_extractor_fn: schemas_src.extractors is not importable; "
            "returning None for %s",
            jurisdiction,
        )
        return None
    for fn_name in candidates:
        fn = getattr(_extractors, fn_name, None)
        if fn is not None:
            return fn
    logger.warning(
        "get_jurisdiction_extractor_fn: none of %s registered in schemas_src.extractors",
        candidates,
    )
    return None


def serialise_spec(spec: Any) -> dict[str, Any]:
    """Serialise a `<Jur>SubjectSpec` Pydantic model or dict to a Convex-friendly dict."""
    if spec is None:
        return {}
    if hasattr(spec, "model_dump"):
        try:
            return dict(spec.model_dump(exclude_none=True))
        except Exception:
            return {}
    if hasattr(spec, "dict"):
        try:
            return dict(spec.dict(exclude_none=True))
        except Exception:
            return {}
    if isinstance(spec, dict):
        return dict(spec)
    return {}


def materialise_subject_spec_to_convex(
    jurisdiction: str,
    subject_slug: str,
    spec: Any,
    *,
    pdf_path: str | None = None,
    source_url: str | None = None,
) -> bool:
    """Materialise an extracted `<Jur>SubjectSpec` into Convex, degrading gracefully offline."""
    table_name = JURISDICTION_CONVEX_TABLES.get(jurisdiction.lower())
    if not table_name:
        logger.warning(
            "materialise_subject_spec_to_convex: unknown jurisdiction %r",
            jurisdiction,
        )
        return False
    serialised = serialise_spec(spec)
    if not serialised:
        logger.info(
            "materialise_subject_spec_to_convex: empty serialisation for "
            "%s/%s — skipping Convex write",
            jurisdiction,
            subject_slug,
        )
        return False

    try:
        from convex import ConvexClient  # type: ignore[import-not-found]
    except ImportError:
        return False

    try:
        client = ConvexClient(
            os.environ.get("CONVEX_URL", "http://localhost:3210"),
        )
        payload = {
            "subjectSlug": subject_slug,
            "jurisdiction": jurisdiction.lower(),
            "sourcePdf": pdf_path or "",
            "sourceUrl": source_url or "",
            "stage": serialised.get("stage", "LEAVING_CERT"),
            "displayName": serialised.get("display_name", ""),
            "displayNameGa": serialised.get("display_name_ga", ""),
            "displayNameLocal": serialised.get("display_name_local", ""),
            "awardDescriptor": serialised.get("award_descriptor", ""),
            "descriptorVocabulary": serialised.get("descriptor_vocabulary", []),
            "keyCompetencies": serialised.get("key_competencies", []),
            "language": serialised.get("language", "en"),
            "year": serialised.get("year", 0),
            "page": serialised.get("page", 0),
            "payloadJson": json.dumps(serialised),
            "createdAt": int(__import__("time").time() * 1000),
        }
        client.mutation(f"{table_name}:create", payload)
        return True
    except Exception as exc:
        logger.debug(
            "materialise_subject_spec_to_convex: Convex write skipped for "
            "%s/%s: %s",
            jurisdiction,
            subject_slug,
            exc,
        )
        return False


def invoke_jurisdiction_extractor(
    jurisdiction: str,
    pdf_path: str | os.PathLike[str],
    subject_slug: str,
    *,
    source_url: str | None = None,
    stage: str = "LEAVING_CERT",
    prefilter_fn: Any = None,
    jev_prompt_hash: str = "",
) -> dict[str, Any]:
    """Read PDF -> (optional System-1 prefilter) -> structured extract -> Convex."""
    jur = jurisdiction.lower()
    fn = get_jurisdiction_extractor_fn(jur)
    if fn is None:
        return {
            "extracted": False,
            "spec": {},
            "convex_written": False,
            "reason": "extractor_function_not_registered",
            "jev_prompt_hash": jev_prompt_hash,
            "chunks_total": 0,
            "chunks_survived": 0,
        }
    try:
        pdf_text = read_pdf_text(pdf_path)
    except (FileNotFoundError, RuntimeError) as exc:
        return {
            "extracted": False,
            "spec": {},
            "convex_written": False,
            "reason": str(exc),
            "jev_prompt_hash": jev_prompt_hash,
            "chunks_total": 0,
            "chunks_survived": 0,
        }
    if not pdf_text.strip():
        return {
            "extracted": False,
            "spec": {},
            "convex_written": False,
            "reason": "pdf_text_empty (scanned or encrypted PDF)",
            "jev_prompt_hash": jev_prompt_hash,
            "chunks_total": 0,
            "chunks_survived": 0,
        }
    chunks = [c for c in pdf_text.split("\n\n") if c.strip()]
    chunks_total = len(chunks)
    if prefilter_fn is not None:
        kept_chunks = [c for c in chunks if bool(prefilter_fn(c))]
        chunks_survived = len(kept_chunks)
        if not kept_chunks:
            return {
                "extracted": False,
                "spec": {},
                "convex_written": False,
                "reason": "filtered_by_system1_gate",
                "jev_prompt_hash": jev_prompt_hash,
                "chunks_total": chunks_total,
                "chunks_survived": 0,
            }
        pdf_text = "\n\n".join(kept_chunks)
    else:
        chunks_survived = chunks_total
    try:
        spec = fn(
            pdf_text=pdf_text,
            subject_slug=subject_slug,
            stage=stage,
            source_url=source_url or "",
        )
    except Exception as exc:
        logger.exception(
            "invoke_jurisdiction_extractor: %s failed for %s/%s: %s",
            JURISDICTION_EXTRACTOR_FUNCTIONS.get(jur, "?"),
            jur,
            subject_slug,
            exc,
        )
        return {
            "extracted": False,
            "spec": {},
            "convex_written": False,
            "reason": f"extractor_call_failed:{type(exc).__name__}",
            "jev_prompt_hash": jev_prompt_hash,
            "chunks_total": chunks_total,
            "chunks_survived": chunks_survived,
        }
    serialised = serialise_spec(spec)
    convex_ok = materialise_subject_spec_to_convex(
        jur,
        subject_slug,
        spec,
        pdf_path=str(pdf_path),
        source_url=source_url,
    )
    return {
        "extracted": True,
        "spec": serialised,
        "convex_written": convex_ok,
        "reason": None,
        "jev_prompt_hash": jev_prompt_hash,
        "chunks_total": chunks_total,
        "chunks_survived": chunks_survived,
    }


__all__ = [
    "JURISDICTION_CONVEX_TABLES",
    "JURISDICTION_EXTRACTOR_FALLBACKS",
    "JURISDICTION_EXTRACTOR_FUNCTIONS",
    "PYPDF_AVAILABLE",
    "STRUCTURED_EXTRACTORS_AVAILABLE",
    "get_jurisdiction_extractor_fn",
    "invoke_jurisdiction_extractor",
    "materialise_subject_spec_to_convex",
    "read_pdf_text",
    "serialise_spec",
]
