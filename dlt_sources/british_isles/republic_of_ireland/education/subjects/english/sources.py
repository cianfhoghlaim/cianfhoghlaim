"""English DLT source — Cianfhoghlaim Oideachais.

Reads NCCA Leaving Certificate English + Junior Cycle English PDFs.
2 NCCA levels (OL + HL) + JC.
"""
from __future__ import annotations

import hashlib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import dlt

REPO_ROOT = Path(__file__).resolve().parents[6]
LC_ENGL_CORPUS = REPO_ROOT / "downloads" / "british_isles" / "republic_of_ireland" / "leaving_certificate" / "english"
JC_CORPUS = REPO_ROOT / "downloads" / "british_isles" / "republic_of_ireland" / "junior_cycle"
ENGL_CORPUS = LC_ENGL_CORPUS


def _pdf_metadata(path: Path) -> dict[str, Any]:
    h = hashlib.sha256()
    size = path.stat().st_size
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    try:
        rel = str(path.relative_to(REPO_ROOT))
    except ValueError:
        rel = str(path)
    stage = "junior_cycle" if "junior_cycle" in rel or path.name.lower().startswith("jc_") else "leaving_certificate"
    return {"path": rel, "filename": path.name, "sha256": h.hexdigest(), "size_bytes": size, "language": "en", "stage": stage}


@dlt.source(name="english_lc")
def engl_source(language: str | None = None, use_structured: bool = True) -> list[Any]:
    return [_engl_syllabus(language, use_structured), _engl_papers(language, use_structured), _engl_marking_schemes(language, use_structured)]


def _list_pdfs(language: str | None) -> list[Path]:
    out: list[Path] = []
    if LC_ENGL_CORPUS.exists():
        out.extend(sorted(LC_ENGL_CORPUS.glob("*.pdf")))
    if JC_CORPUS.exists():
        out.extend(sorted(p for p in JC_CORPUS.glob("*english*.pdf") if p.is_file()))
    return out


@dlt.resource(name="engl_syllabus", write_disposition="merge", primary_key=["sha256"])
def _engl_syllabus(language: str | None, use_structured: bool) -> Iterator[dict[str, Any]]:
    from schemas_src import extractors as b
    syllabus_pdfs = [
        p for p in _list_pdfs(language)
        if any(tok in p.name.lower() for tok in ("syllabus", "scsec", "spec", "jc_english_20", "guidelines"))
    ]
    for pdf in syllabus_pdfs:
        meta = _pdf_metadata(pdf)
        text = _pdf_to_text(pdf)
        if not use_structured:
            yield {**meta, "text_excerpt": text[:4000], "syllabus": None}
            continue
        syllabus = b.ExtractCurriculumSyllabus(text)
        yield {**meta, "syllabus": syllabus.model_dump()}


@dlt.resource(name="engl_past_papers", write_disposition="merge", primary_key=["sha256"])
def _engl_papers(language: str | None, use_structured: bool) -> Iterator[dict[str, Any]]:
    from schemas_src import extractors as b
    paper_pdfs = [
        p for p in _list_pdfs(language)
        if any(tag in p.name.upper() for tag in ("ALP", "GLP", "TASK"))
    ]
    for pdf in paper_pdfs:
        meta = _pdf_metadata(pdf)
        text = _pdf_to_text(pdf)
        if not use_structured:
            yield {**meta, "text_excerpt": text[:4000], "paper": None}
            continue
        paper = b.ExtractExamPaperLayout(text)
        yield {**meta, "paper": paper.model_dump()}


@dlt.resource(name="engl_marking_schemes", write_disposition="merge", primary_key=["sha256"])
def _engl_marking_schemes(language: str | None, use_structured: bool) -> Iterator[dict[str, Any]]:
    from schemas_src import extractors as b
    scheme_pdfs = [
        p for p in _list_pdfs(language)
        if any(tok in p.name.lower() for tok in ("marking", "scheme", "examiner", "assessment_guidelines", "insights"))
    ]
    for pdf in scheme_pdfs:
        meta = _pdf_metadata(pdf)
        text = _pdf_to_text(pdf)
        if not use_structured:
            yield {**meta, "text_excerpt": text[:4000], "marking_scheme": None}
            continue
        scheme = b.ExtractMarkingSchemeGuideline(text)
        yield {**meta, "marking_scheme": scheme.model_dump()}


def _pdf_to_text(pdf: Path) -> str:
    try:
        import fitz
        doc = fitz.open(str(pdf))
        return "\n".join(page.get_text() for page in doc)
    except ImportError:
        try:
            import pdfplumber
            with pdfplumber.open(str(pdf)) as pdf_doc:
                return "\n".join(page.extract_text() or "" for page in pdf_doc.pages)
        except ImportError:
            raise RuntimeError("Install PyMuPDF or pdfplumber") from None
