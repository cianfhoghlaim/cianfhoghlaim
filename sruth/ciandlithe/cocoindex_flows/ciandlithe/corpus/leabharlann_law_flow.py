# CIANDLITHE — `cocoindex_flows/ciandlithe/corpus/leabharlann_law_flow.py`
#
# Per the openspec/changes/ciandlithe-leabharlann-corpus-ingest-v1/
# specs/ciandlithe-leabharlann-corpus/spec.md, Requirement: The 2
# CocoIndex corpus flows.
#
# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
#
# Per LICENSE.md §3.8 + §5.2:
#   - osint_ceiling_enforced = True (always)
#   - analyst_review_required = True (always)
#   - PoI clause: non-public individuals are never named
"""ciandlithe leabharlann_law_flow — law PDF & Markdown corpus ingestion.

Walks ``leabharlann/gemini_deep_research/law/`` (read-only), extracts full text
from every PDF (via ``LazyPDFFactory`` / PyMuPDF across all pages) and
companion Markdown (``.md``) document, classifies each via
``CohortClassifier``, chunks text with overlap, and binds the canonical
``google/embeddinggemma-2`` CocoIndex v1 shared lifespan.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ._classifier import (
    Classification,
    CohortClassifier,
    classify_by_filename,
    classify_by_text,
)
from ._pdf_text import PdfTextExtractor

logger = logging.getLogger(__name__)

# CocoIndex is optional — degrade gracefully.
try:
    import cocoindex as _coco  # type: ignore[import-not-found]

    from ..._shared import (
        DEFAULT_EMBED_MODEL,
        EMBEDDER,  # noqa: F401
        LANCE_DB,  # noqa: F401
        shared_lifespan,  # noqa: F401
    )

    COCOINDEX_AVAILABLE = True
except ImportError:
    COCOINDEX_AVAILABLE = False
    _coco = None  # type: ignore[assignment]
    DEFAULT_EMBED_MODEL = os.environ.get("CIANDLITHE_EMBED_MODEL", "google/embeddinggemma-2")


EMBED_MODEL = DEFAULT_EMBED_MODEL

_DEFAULT_LEABHARLANN_CANDIDATE = (
    Path.home() / "dev" / "leabharlann"
    if (Path.home() / "dev" / "leabharlann").exists()
    else Path.home() / "dev" / "cianfhoghlaim" / "leabharlann"
)
DEFAULT_LEABHARLANN_ROOT = os.environ.get(
    "LEABHARLANN_ROOT",
    str(_DEFAULT_LEABHARLANN_CANDIDATE),
)
LAW_ROOT = Path(DEFAULT_LEABHARLANN_ROOT) / "gemini_deep_research" / "law"

_COURT_HINTS = re.compile(
    r"(court|judgment|judgement|lawsuit|claim|malpractice|discrimination|tribunal|wrc|echr|qub|garda|ucl)",
    re.IGNORECASE,
)


@dataclass
class ChunkRecord:
    """One chunk of one PDF/Markdown document after extraction + classification."""

    doc_id: str
    path: str
    filename: str
    page: int
    chunk_index: int
    text: str
    cohort: str
    jurisdiction: str
    case_cluster: str
    source_pdf_urls: list[str]
    extraction_confidence: float
    embed_model: str = EMBED_MODEL
    source_format: str = "pdf"
    extractor_used: str = "pymupdf"
    osint_ceiling_enforced: bool = True
    analyst_review_required: bool = True
    char_count: int = 0


@dataclass
class FlowResult:
    """The output of running the law flow."""

    flow_name: str
    embed_model: str = EMBED_MODEL
    total_pdfs: int = 0
    total_documents: int = 0
    successful_pdfs: int = 0
    failed_pdfs: int = 0
    classified_as_unclassified: int = 0
    total_chunks: int = 0
    total_chars: int = 0
    chunks: list[ChunkRecord] = field(default_factory=list)


def list_law_pdfs(root: Path | None = None) -> list[Path]:
    """Return the sorted list of law PDFs on disk."""
    root = root or LAW_ROOT
    if not root.exists():
        return []
    return sorted(p for p in root.rglob("*.pdf") if p.is_file())


def list_law_documents(root: Path | None = None) -> list[Path]:
    """Return the sorted list of law PDFs and companion Markdown files on disk."""
    root = root or LAW_ROOT
    if not root.exists():
        return []
    return sorted(
        p
        for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in {".pdf", ".md"}
    )


def _chunk_text(text: str, target_chars: int = 1000, overlap_chars: int = 200) -> list[str]:
    """Plain-text chunker splitting on paragraphs then sentences with overlap."""
    if not text:
        return []
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= target_chars:
            current = f"{current}\n\n{para}".strip() if current else para
        else:
            if current:
                chunks.append(current)
            if len(para) > target_chars:
                sentences = [s.strip() for s in para.split(". ") if s.strip()]
                s_buf = ""
                for s in sentences:
                    if len(s_buf) + len(s) + 2 <= target_chars:
                        s_buf = f"{s_buf}. {s}".strip() if s_buf else s
                    else:
                        if s_buf:
                            chunks.append(s_buf)
                        s_buf = s
                current = s_buf if s_buf else ""
            else:
                current = para
    if current:
        chunks.append(current)
    if overlap_chars > 0 and len(chunks) > 1:
        overlapped: list[str] = [chunks[0]]
        for i in range(1, len(chunks)):
            tail = overlapped[-1][-overlap_chars:]
            overlapped.append(f"{tail}\n\n{chunks[i]}")
        chunks = overlapped
    return chunks


def _extract_markdown_classification(md_path: Path, text: str) -> Classification:
    """Classify a Markdown document using filename + first 4k chars."""
    filename_cluster = classify_by_filename(md_path)
    cohort, jurisdiction, pattern = classify_by_text(text[:4000], filename_cluster)
    if cohort == "unclassified" and filename_cluster is not None:
        cohort = CohortClassifier._cohort_for_cluster(filename_cluster)
        pattern = f"filename:{filename_cluster}"
    if jurisdiction == "UNKNOWN":
        jurisdiction = CohortClassifier._jurisdiction_for_filename(md_path)
    confidence = 0.7 if (filename_cluster is not None and pattern.startswith("filename:")) else (0.85 if pattern else 0.4)
    return Classification(
        cohort=cohort,
        jurisdiction=jurisdiction,
        case_cluster=filename_cluster or "unclassified",
        confidence=confidence,
        matched_pattern=pattern,
    )


def _extract_pdf_via_factory(pdf_path: Path) -> tuple[str, int, str] | None:
    """Try extracting PDF Markdown via LazyPDFFactory (STATUTE / COURT_JUDGMENT)."""
    try:
        from meaisinfhoghlaim.document_factory.base import DocumentSource
        from meaisinfhoghlaim.document_factory.pdf_factory import LazyPDFFactory
    except ImportError:
        return None

    doc_source = (
        DocumentSource.COURT_JUDGMENT
        if _COURT_HINTS.search(pdf_path.name)
        else DocumentSource.STATUTE
    )
    try:
        factory = LazyPDFFactory()
        try:
            asyncio.get_running_loop()
            return None
        except RuntimeError:
            res = asyncio.run(factory.extract(pdf_path, document_source=doc_source))
        if getattr(res, "success", False) and (res.content_text or "").strip():
            return (
                res.content_text,
                int(getattr(res, "pages_extracted", 1) or 1),
                str(getattr(res, "extractor_used", "lazy_pdf_factory")),
            )
    except Exception as exc:  # noqa: BLE001
        logger.debug("lazy_pdf_factory_fallback", extra={"pdf_path": str(pdf_path), "error": str(exc)})
    return None


def _process_one_document(
    doc_path: Path,
    extractor: PdfTextExtractor,
    classifier: CohortClassifier,
) -> list[ChunkRecord]:
    """Extract text + classify + chunk one PDF or Markdown document."""
    ext = doc_path.suffix.lower()
    if ext == ".md":
        try:
            text = doc_path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            logger.warning("markdown_read_failed", extra={"path": str(doc_path), "error": str(exc)})
            return []
        if not text.strip():
            return []
        classification = _extract_markdown_classification(doc_path, text)
        chunks_text = _chunk_text(text)
        return [
            ChunkRecord(
                doc_id=f"{doc_path}#{i}",
                path=str(doc_path),
                filename=doc_path.name,
                page=0,
                chunk_index=i,
                text=chunk,
                cohort=classification.cohort,
                jurisdiction=classification.jurisdiction,
                case_cluster=classification.case_cluster,
                source_pdf_urls=[str(doc_path)],
                extraction_confidence=classification.confidence,
                embed_model=EMBED_MODEL,
                source_format="md",
                extractor_used="markdown_reader",
                char_count=len(chunk),
            )
            for i, chunk in enumerate(chunks_text)
        ]

    # PDF path: try LazyPDFFactory first, fall back to multi-page PyMuPDF spans
    classification = classifier.classify(doc_path)
    factory_out = _extract_pdf_via_factory(doc_path)
    if factory_out is not None:
        full_text, _pages, extractor_used = factory_out
        chunks_with_pages = [(0, c) for c in _chunk_text(full_text)]
    else:
        try:
            doc = extractor.extract(doc_path)
        except Exception as exc:  # noqa: BLE001
            logger.warning("pdf_extract_failed", extra={"pdf_path": str(doc_path), "error": str(exc)})
            return []
        if doc.char_count == 0:
            return []
        extractor_used = "pymupdf"
        chunks_with_pages = []
        for span in doc.spans:
            for chunk in _chunk_text(span.text):
                chunks_with_pages.append((span.page, chunk))

    return [
        ChunkRecord(
            doc_id=f"{doc_path}#{i}",
            path=str(doc_path),
            filename=doc_path.name,
            page=page_num,
            chunk_index=i,
            text=chunk,
            cohort=classification.cohort,
            jurisdiction=classification.jurisdiction,
            case_cluster=classification.case_cluster,
            source_pdf_urls=[str(doc_path)],
            extraction_confidence=classification.confidence,
            embed_model=EMBED_MODEL,
            source_format="pdf",
            extractor_used=extractor_used,
            char_count=len(chunk),
        )
        for i, (page_num, chunk) in enumerate(chunks_with_pages)
    ]


def _process_one_pdf(
    pdf_path: Path,
    extractor: PdfTextExtractor,
    classifier: CohortClassifier,
) -> list[ChunkRecord]:
    """Backward-compatible wrapper over ``_process_one_document``."""
    return _process_one_document(pdf_path, extractor, classifier)


def run_law_flow(
    root: Path | None = None,
    *,
    write_to: Path | None = None,
    limit: int | None = None,
) -> FlowResult:
    """Execute the law corpus ingestion pipeline over PDFs and companion Markdown."""
    root = root or LAW_ROOT
    result = FlowResult(flow_name="leabharlann_law_flow", embed_model=EMBED_MODEL)

    docs = list_law_documents(root)
    if limit is not None:
        docs = docs[:limit]
    result.total_documents = len(docs)
    result.total_pdfs = sum(1 for p in docs if p.suffix.lower() == ".pdf")
    if not docs:
        logger.warning("no_law_documents_found", extra={"root": str(root)})
        return result

    extractor = PdfTextExtractor()
    classifier = CohortClassifier()

    for doc_path in docs:
        records = _process_one_document(doc_path, extractor, classifier)
        if not records:
            result.failed_pdfs += 1
            continue
        result.successful_pdfs += 1
        result.chunks.extend(records)
        result.total_chunks += len(records)
        result.total_chars += sum(r.char_count for r in records)
        if records[0].cohort == "unclassified":
            result.classified_as_unclassified += 1

    if write_to is not None:
        write_to.parent.mkdir(parents=True, exist_ok=True)
        with write_to.open("w", encoding="utf-8") as f:
            for r in result.chunks:
                f.write(
                    json.dumps(
                        {
                            "doc_id": r.doc_id,
                            "path": r.path,
                            "filename": r.filename,
                            "page": r.page,
                            "chunk_index": r.chunk_index,
                            "text": r.text,
                            "cohort": r.cohort,
                            "jurisdiction": r.jurisdiction,
                            "case_cluster": r.case_cluster,
                            "source_pdf_urls": r.source_pdf_urls,
                            "extraction_confidence": r.extraction_confidence,
                            "embed_model": r.embed_model,
                            "source_format": r.source_format,
                            "extractor_used": r.extractor_used,
                            "osint_ceiling_enforced": r.osint_ceiling_enforced,
                            "analyst_review_required": r.analyst_review_required,
                            "char_count": r.char_count,
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
        logger.info("law_flow_wrote", extra={"path": str(write_to), "rows": len(result.chunks)})

    logger.info(
        "law_flow_done",
        extra={
            "total_documents": result.total_documents,
            "successful_pdfs": result.successful_pdfs,
            "total_chunks": result.total_chunks,
            "embed_model": result.embed_model,
            "unclassified": result.classified_as_unclassified,
        },
    )
    return result


# ---------------------------------------------------------------------------
# CocoIndex v1.3+ decorator layer (R2 — module-scope App)
# ---------------------------------------------------------------------------
if COCOINDEX_AVAILABLE:

    @_coco.fn(memo=True)  # type: ignore[misc]
    async def leabharlann_law_flow(
        root: Path = LAW_ROOT,
        table: Any = None,
        classifier_out: dict[str, Any] | None = None,
    ) -> FlowResult:
        """CocoIndex v1 processor orchestrating PDF/Markdown extraction + embedding config."""
        result = run_law_flow(root)
        if classifier_out is not None:
            classifier_out["flow_name"] = result.flow_name
            classifier_out["embed_model"] = result.embed_model
            classifier_out["total_documents"] = result.total_documents
            classifier_out["total_pdfs"] = result.total_pdfs
            classifier_out["successful_pdfs"] = result.successful_pdfs
            classifier_out["total_chunks"] = result.total_chunks
        return result

    app = _coco.App(
        _coco.AppConfig(name="LeabharlannLawFlow"),
        leabharlann_law_flow,
    )
else:
    app = None


__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBED_MODEL",
    "LAW_ROOT",
    "ChunkRecord",
    "FlowResult",
    "app",
    "list_law_documents",
    "list_law_pdfs",
    "run_law_flow",
]
