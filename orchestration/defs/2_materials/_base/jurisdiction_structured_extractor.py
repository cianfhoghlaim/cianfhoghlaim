"""Shared structured-extractor helpers for the 5 per-jurisdiction Dagster orchestrators.

Invokes the canonical `schemas_src.extractors.Extract<Jurisdiction>SubjectSpec`
callables (`ExtractEnglandSubjectSpec`, `ExtractWalesSubjectSpec`,
`ExtractScotlandSubjectSpec`, `ExtractNorthernIrelandSubjectSpec`,
`ExtractIsleOfManSubjectSpec`) and materialises validated specs into Convex.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dlt_sources.british_isles._cross.jurisdiction_pipeline_base import (
    DOWNLOADS_BI_ROOT,
    JURISDICTION_TO_DIR,
    JURISDICTION_TO_SLUG,
)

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


def resolve_jurisdiction_pdf_path(
    jurisdiction: str,
    pdf_path: str | os.PathLike[str],
    subject_slug: str,
    stage: str = "",
) -> Path | None:
    """Resolve an existing local PDF path on disk (checking explicit path, then `DOWNLOADS_BI_ROOT`)."""
    raw = str(pdf_path or "").strip()
    if raw and not raw.startswith(("http://", "https://", "s3://")):
        direct = Path(raw)
        if direct.is_file():
            return direct
    sub_dir_name = JURISDICTION_TO_DIR.get(jurisdiction.lower(), jurisdiction.lower())
    sub_root = DOWNLOADS_BI_ROOT / sub_dir_name
    if not sub_root.is_dir():
        return None
    stage_low = stage.lower().replace("-", "_")
    subj_low = subject_slug.lower().replace("-", "_")
    candidates: list[Path] = []
    for p in sorted(sub_root.rglob("*.pdf")):
        rel_low = p.relative_to(sub_root).as_posix().lower()
        if subj_low in rel_low:
            candidates.append(p)
    if not candidates:
        return None
    if stage_low:
        staged = [p for p in candidates if stage_low in p.as_posix().lower()]
        if staged:
            return staged[0]
    return candidates[0]


def read_pdf_text_with_meta(
    pdf_path: str | os.PathLike[str],
    *,
    jurisdiction: str = "",
    write_sidecar: bool = True,
) -> tuple[str, str, int]:
    """Extract Markdown/text from a PDF via cached `.md` sidecar -> `LazyPDFFactory` (Docling/PyMuPDF4LLM/Gemma4OCR) -> `pypdf`."""
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"canonical PDF not found: {path}")

    sidecar = path.with_suffix(".md")
    if sidecar.is_file() and sidecar.stat().st_size > 80:
        txt = sidecar.read_text(encoding="utf-8", errors="replace")
        return txt, "cached_md", max(1, txt.count("<!-- Page ") or (txt.count("\f") + 1))

    try:
        from meaisinfhoghlaim.document_factory.base import DocumentSource
        from meaisinfhoghlaim.document_factory.pdf_factory import LazyPDFFactory

        src = DocumentSource.CCEA if "northern_ireland" in jurisdiction.lower() else DocumentSource.NCCA
        factory = LazyPDFFactory()
        conv = factory.get_best_converter(path, src)
        if conv is not None:
            res = asyncio.run(conv.extract(path))
            if res.success and len((res.content_text or "").strip()) > 60:
                if write_sidecar:
                    with ExceptionSilencer():
                        sidecar.write_text(res.content_text, encoding="utf-8")
                return res.content_text, res.extractor_used or conv.name, max(1, res.pages_extracted or 1)
    except Exception:
        pass

    try:
        import fitz
        import pymupdf4llm

        doc = fitz.open(str(path))
        pages = max(1, len(doc))
        doc.close()
        md = pymupdf4llm.to_markdown(str(path))
        if len(md.strip()) < 60:
            # Scanned or low-text PDF: try Gemma 4 VLM OCR on :8888 if reachable
            from meaisinfhoghlaim.document_factory.converters.deepseekocr_converter import (
                Gemma4OCRConverter,
            )

            vlm = Gemma4OCRConverter()
            res = asyncio.run(vlm.extract(path))
            if res.success and len((res.content_text or "").strip()) > 40:
                if write_sidecar:
                    with ExceptionSilencer():
                        sidecar.write_text(res.content_text, encoding="utf-8")
                return res.content_text, "gemma4ocr", pages
        if md.strip():
            if write_sidecar:
                with ExceptionSilencer():
                    sidecar.write_text(md, encoding="utf-8")
            return md, "pymupdf4llm", pages
    except Exception:
        pass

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
    joined = "\n\n".join(chunks)
    if joined.strip() and write_sidecar:
        with ExceptionSilencer():
            sidecar.write_text(joined, encoding="utf-8")
    return joined, "pypdf", max(1, len(reader.pages))


class ExceptionSilencer:
    def __enter__(self) -> None:
        return None

    def __exit__(self, *_exc: object) -> bool:
        return True


def read_pdf_text(pdf_path: str | os.PathLike[str]) -> str:
    """Extract raw/Markdown text from a PDF on disk."""
    txt, _, _ = read_pdf_text_with_meta(pdf_path, write_sidecar=False)
    return txt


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


def persist_extraction_to_ducklake(
    *,
    jurisdiction: str,
    stage: str,
    subject_slug: str,
    pdf_path: Path,
    source_url: str | None,
    markdown_text: str,
    converter_used: str,
    page_count: int,
    spec_dict: dict[str, Any] | None,
) -> bool:
    """Persist Zone-A public document Markdown + validated Pydantic SubjectSpec to `education_curricula_public.duckdb`."""
    norm = str(pdf_path).replace("\\", "/").lower()
    if any(m in norm for m in ("dlithe_vault", "chosaint_vault", "/identity/", "stedding/artifacts/")):
        return False
    try:
        import duckdb

        stedding_root = DOWNLOADS_BI_ROOT.parents[1]
        db_path = stedding_root / "lakehouse" / "education_curricula_public.duckdb"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        sha = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        slug = JURISDICTION_TO_SLUG.get(jurisdiction.lower(), jurisdiction.lower())
        doc_id = f"{slug}_{stage.lower()}_{subject_slug.lower()}_{sha[:12]}"
        now = datetime.now(UTC).replace(tzinfo=None)
        con = duckdb.connect(str(db_path))
        try:
            con.execute("CREATE SCHEMA IF NOT EXISTS cianfhoghlaim")
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS cianfhoghlaim.extracted_documents (
                    document_id VARCHAR PRIMARY KEY,
                    subnation_slug VARCHAR NOT NULL,
                    jurisdiction VARCHAR NOT NULL,
                    stage VARCHAR NOT NULL,
                    subject_slug VARCHAR NOT NULL,
                    filename VARCHAR NOT NULL,
                    local_path VARCHAR NOT NULL,
                    source_url VARCHAR,
                    sha256 VARCHAR NOT NULL,
                    page_count INTEGER,
                    converter_used VARCHAR NOT NULL,
                    char_count INTEGER NOT NULL,
                    markdown_text VARCHAR NOT NULL,
                    extracted_at TIMESTAMP
                )
                """
            )
            con.execute(
                """
                INSERT OR REPLACE INTO cianfhoghlaim.extracted_documents VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                [
                    doc_id,
                    slug,
                    jurisdiction.lower(),
                    stage.lower(),
                    subject_slug.lower(),
                    pdf_path.name,
                    str(pdf_path),
                    source_url or "",
                    sha,
                    page_count,
                    converter_used,
                    len(markdown_text),
                    markdown_text,
                    now,
                ],
            )
            if spec_dict:
                con.execute(
                    """
                    CREATE TABLE IF NOT EXISTS cianfhoghlaim.subject_specs (
                        spec_id VARCHAR PRIMARY KEY,
                        document_id VARCHAR NOT NULL,
                        subnation_slug VARCHAR NOT NULL,
                        jurisdiction VARCHAR NOT NULL,
                        stage VARCHAR NOT NULL,
                        subject_slug VARCHAR NOT NULL,
                        display_name VARCHAR,
                        award_descriptor VARCHAR,
                        source_pdf VARCHAR NOT NULL,
                        source_url VARCHAR,
                        payload_json VARCHAR NOT NULL,
                        extracted_at TIMESTAMP
                    )
                    """
                )
                con.execute(
                    """
                    INSERT OR REPLACE INTO cianfhoghlaim.subject_specs VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                    )
                    """,
                    [
                        f"spec_{doc_id}",
                        doc_id,
                        slug,
                        jurisdiction.lower(),
                        stage.lower(),
                        subject_slug.lower(),
                        str(spec_dict.get("display_name") or spec_dict.get("title") or subject_slug),
                        str(spec_dict.get("award_descriptor") or spec_dict.get("qualification") or stage),
                        pdf_path.name,
                        source_url or "",
                        json.dumps(spec_dict, ensure_ascii=False),
                        now,
                    ],
                )
        finally:
            con.close()
        return True
    except Exception as exc:
        logger.debug("persist_extraction_to_ducklake skipped: %s", exc)
        return False


def invoke_jurisdiction_extractor(
    jurisdiction: str,
    pdf_path: str | os.PathLike[str],
    subject_slug: str,
    *,
    source_url: str | None = None,
    stage: str = "GCSE",
    prefilter_fn: Any = None,
    jev_prompt_hash: str = "",
) -> dict[str, Any]:
    """Read PDF -> (optional System-1 prefilter) -> structured extract -> DuckLake + Convex."""
    jur = jurisdiction.lower()
    fn = get_jurisdiction_extractor_fn(jur)
    if fn is None:
        return {
            "extracted": False,
            "spec": {},
            "convex_written": False,
            "ducklake_written": False,
            "reason": "extractor_function_not_registered",
            "jev_prompt_hash": jev_prompt_hash,
            "chunks_total": 0,
            "chunks_survived": 0,
        }
    resolved_pdf = resolve_jurisdiction_pdf_path(jur, pdf_path, subject_slug, stage)
    if resolved_pdf is None:
        return {
            "extracted": False,
            "spec": {},
            "convex_written": False,
            "ducklake_written": False,
            "reason": f"canonical PDF not found for {jur}/{stage}/{subject_slug} ({pdf_path})",
            "jev_prompt_hash": jev_prompt_hash,
            "chunks_total": 0,
            "chunks_survived": 0,
        }
    try:
        pdf_text, converter_used, page_count = read_pdf_text_with_meta(
            resolved_pdf, jurisdiction=jur, write_sidecar=True
        )
    except (FileNotFoundError, RuntimeError) as exc:
        return {
            "extracted": False,
            "spec": {},
            "convex_written": False,
            "ducklake_written": False,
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
            "ducklake_written": False,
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
        sig_params = set(getattr(fn, "__signature__", None).parameters.keys()) if hasattr(fn, "__signature__") else set()
        call_kwargs: dict[str, Any] = {}
        if "pdf_text" in sig_params or not sig_params:
            call_kwargs["pdf_text"] = pdf_text[:28000]
        elif "text" in sig_params:
            call_kwargs["text"] = pdf_text[:28000]
        if "subject_slug" in sig_params or not sig_params:
            call_kwargs["subject_slug"] = subject_slug
        elif "subject" in sig_params:
            call_kwargs["subject"] = subject_slug
        if "stage" in sig_params or not sig_params:
            call_kwargs["stage"] = stage
        elif "level" in sig_params:
            call_kwargs["level"] = stage
        if "source_url" in sig_params or not sig_params:
            call_kwargs["source_url"] = source_url or str(resolved_pdf)
        spec = fn(**call_kwargs)
    except Exception as exc:
        logger.exception(
            "invoke_jurisdiction_extractor: %s failed for %s/%s: %s",
            JURISDICTION_EXTRACTOR_FUNCTIONS.get(jur, "?"),
            jur,
            subject_slug,
            exc,
        )
        persist_extraction_to_ducklake(
            jurisdiction=jur,
            stage=stage,
            subject_slug=subject_slug,
            pdf_path=resolved_pdf,
            source_url=source_url,
            markdown_text=pdf_text,
            converter_used=converter_used,
            page_count=page_count,
            spec_dict=None,
        )
        return {
            "extracted": False,
            "spec": {},
            "convex_written": False,
            "ducklake_written": True,
            "reason": f"extractor_call_failed:{type(exc).__name__}",
            "jev_prompt_hash": jev_prompt_hash,
            "chunks_total": chunks_total,
            "chunks_survived": chunks_survived,
        }
    serialised = serialise_spec(spec)
    ducklake_ok = persist_extraction_to_ducklake(
        jurisdiction=jur,
        stage=stage,
        subject_slug=subject_slug,
        pdf_path=resolved_pdf,
        source_url=source_url,
        markdown_text=pdf_text,
        converter_used=converter_used,
        page_count=page_count,
        spec_dict=serialised,
    )
    convex_ok = materialise_subject_spec_to_convex(
        jur,
        subject_slug,
        spec,
        pdf_path=str(resolved_pdf),
        source_url=source_url,
    )
    return {
        "extracted": True,
        "spec": serialised,
        "convex_written": convex_ok,
        "ducklake_written": ducklake_ok,
        "converter_used": converter_used,
        "page_count": page_count,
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
