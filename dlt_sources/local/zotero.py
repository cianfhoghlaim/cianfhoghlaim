"""
Zotero dlt source.

Scans every PDF in `leabharlann/zotero/` (real Zotero storage format) and
yields one row per non-empty PDF. Empty `_.pdf` placeholders are skipped.
Zotero duplicate markers (`__dup0`, `_(N)`) are preserved on the row while
the SHA-256 primary key ensures each unique file is tracked cleanly.

Enriched from `leabharlann/zotero/MANIFEST.tsv`:
- `storage_key` (8-char Zotero attachment key, e.g. `"6P7X74DV"`)
- `original_zotero_name`
- `sha256`

Filename-derived columns:
- `arxiv_id` (e.g. "2504.02890" or "2402" for pre-DOI arXiv IDs)
- `arxiv_version` (e.g. "v2")
- `duplicate_marker` (e.g. "__dup0", "_(1)", or None)
- `title_guess` (heuristic: strip the author/year prefix)

Highlight extraction resource:
- `zotero_highlights`: PyMuPDF (`extract_pdf_annotations`) + optional read-only
  `ZOTERO_SQLITE_PATH` (`load_readonly_zotero_sqlite_annotations`), recording run
  lineage via `observability.run_lineage.RunLineageRecorder`.

Reference: openspec/changes/leabharlann-cocoindex-v1/specs/leabharlann-ingestion/spec.md
"""

from __future__ import annotations

import hashlib
import os
import re
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import structlog

from meaisinfhoghlaim.document_factory.pdf_annotation_extractor import (
    compute_annotation_id,
    extract_pdf_annotations,
    load_readonly_zotero_sqlite_annotations,
    load_zotero_manifest,
)
from observability.run_lineage import RunLineageRecorder

from ._scanner import (
    PathGrammar,
    extract_content,
    scan_directory,
)
from .leabharlann_mirror import to_leabharlann_mirror_url

logger = structlog.get_logger(__name__)


DEFAULT_ZOTERO_ROOT = Path(
    os.environ.get(
        "LEABHARLANN_ZOTERO_ROOT",
        str(Path(__file__).resolve().parents[3] / "leabharlann" / "zotero"),
    )
)

# Patterns.
_ARXIV_DOT_RE = re.compile(r"(\d{4}\.\d{4,5})(v(\d+))?")
_ARXIV_LEGACY_RE = re.compile(r"^(\d{4})__dup\d")
_DUP_MARKER_RE = re.compile(r"(__dup\d+|\(\d+\))")
_TITLE_STRIP_RE = re.compile(
    r"^(?P<authors>[A-Z][a-z]+(?: et al\.)?(?:,?\s+[A-Z][a-z]+)*\s*-\s*)?"
    r"(\d{4}\s*-\s*)?"
    r"(?P<rest>.+?)(?P<ext>\.pdf)?$"
)


def _extract_arxiv_id(file_name: str) -> tuple[str | None, str | None]:
    """Reuse the same logic as the CocoIndex v1 App."""
    m = _ARXIV_DOT_RE.search(file_name)
    if m:
        return m.group(1), f"v{m.group(3)}" if m.group(3) else None
    m2 = _ARXIV_LEGACY_RE.match(file_name)
    if m2:
        return m2.group(1), None
    return None, None


def _extract_duplicate_marker(file_name: str) -> str | None:
    m = _DUP_MARKER_RE.search(file_name)
    return m.group(1) if m else None


def _extract_title_guess(file_name: str) -> str:
    m = _TITLE_STRIP_RE.match(file_name.replace("__dup0", ""))
    if not m:
        return file_name.replace(".pdf", "")
    rest = m.group("rest").strip()
    return rest


def _zotero_grammar(base_path: Path) -> PathGrammar:
    return PathGrammar(
        subject_paths={},
        course_code_pattern=None,
        handwriting_extensions=set(),
        handwriting_subdirs=set(),
    )


def _iter_zotero_documents(
    base_path: str | Path = DEFAULT_ZOTERO_ROOT,
    max_files: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Shared iterator over 100% of non-empty Zotero PDFs enriched with `MANIFEST.tsv`."""
    resolved_base = Path(base_path)
    if not resolved_base.exists():
        logger.warning("zotero_directory_not_found", path=str(resolved_base))
        return

    grammar = _zotero_grammar(resolved_base)
    manifest = load_zotero_manifest(resolved_base / "MANIFEST.tsv")
    yielded = 0

    for row in scan_directory(
        base_path=resolved_base,
        grammar=grammar,
        account="leabharlann_zotero",
        file_types=["pdf"],
        max_files=None,
    ):
        if row.get("status") == "error":
            continue
        file_name = str(row.get("file_name") or "")
        file_size = int(row.get("file_size") or 0)
        # Skip empty `_.pdf` Zotero placeholder or 0-byte files.
        if file_name == "_.pdf" or file_size == 0:
            continue

        arxiv_id, arxiv_version = _extract_arxiv_id(file_name)
        entry = manifest.get(file_name)

        row["arxiv_id"] = arxiv_id
        row["arxiv_version"] = arxiv_version
        row["duplicate_marker"] = _extract_duplicate_marker(file_name)
        row["title_guess"] = _extract_title_guess(file_name)
        row["storage_key"] = entry.storage_key if entry else ""
        row["original_zotero_name"] = (
            entry.original_zotero_name if entry else file_name
        )
        row["sha256"] = (
            entry.sha256 if entry and entry.sha256 else str(row.get("file_hash") or "")
        )
        row["mirror_url"] = to_leabharlann_mirror_url(str(row.get("file_path") or file_name))

        yield row
        yielded += 1
        if max_files is not None and yielded >= max_files:
            return


def _iter_zotero_highlights(
    base_path: str | Path = DEFAULT_ZOTERO_ROOT,
    zotero_sqlite_path: str | Path | None = None,
    max_files: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Extract PDF highlights + optional read-only Zotero SQLite annotations and record lineage."""
    t0 = time.perf_counter()
    resolved_base = Path(base_path)
    env_sqlite = os.environ.get("ZOTERO_SQLITE_PATH", "").strip()
    sqlite_path: Path | None = (
        Path(zotero_sqlite_path)
        if zotero_sqlite_path
        else (Path(env_sqlite) if env_sqlite else None)
    )

    seen_ids: set[str] = set()
    paper_hashes: list[str] = []
    docs_by_storage_key: dict[str, dict[str, Any]] = {}
    emitted = 0

    for doc_row in _iter_zotero_documents(base_path=resolved_base, max_files=max_files):
        file_path = Path(doc_row["file_path"])
        file_hash = str(doc_row["file_hash"])
        storage_key = str(doc_row.get("storage_key") or "")
        paper_hashes.append(file_hash)
        if storage_key and storage_key not in docs_by_storage_key:
            docs_by_storage_key[storage_key] = doc_row

        for ann in extract_pdf_annotations(
            file_path,
            storage_key=storage_key,
            paper_sha256=file_hash,
        ):
            if ann.annotation_id in seen_ids:
                continue
            seen_ids.add(ann.annotation_id)
            out = ann.to_dict()
            out["original_zotero_name"] = doc_row.get("original_zotero_name", doc_row["file_name"])
            out["manifest_sha256"] = doc_row.get("sha256", file_hash[:12])
            out["extracted_at"] = datetime.now(UTC).isoformat()
            emitted += 1
            yield out

    if sqlite_path is not None and sqlite_path.is_file():
        filter_keys = set(docs_by_storage_key.keys()) if docs_by_storage_key else None
        for ann in load_readonly_zotero_sqlite_annotations(
            sqlite_path,
            storage_keys=filter_keys,
        ):
            matched_doc = docs_by_storage_key.get(ann.storage_key)
            out = ann.to_dict()
            if matched_doc is not None:
                paper_sha = str(matched_doc["file_hash"])
                recomputed_id = compute_annotation_id(
                    paper_sha,
                    ann.page_number,
                    ann.bbox,
                    ann.highlighted_text or ann.author_comment,
                )
                out["annotation_id"] = recomputed_id
                out["paper_sha256"] = paper_sha
                out["pdf_path"] = str(matched_doc["file_path"])
                out["file_name"] = str(matched_doc["file_name"])
                out["original_zotero_name"] = matched_doc.get(
                    "original_zotero_name", matched_doc["file_name"]
                )
                out["manifest_sha256"] = matched_doc.get("sha256", paper_sha[:12])
            else:
                out["original_zotero_name"] = ann.file_name
                out["manifest_sha256"] = ann.paper_sha256
            if out["annotation_id"] in seen_ids:
                continue
            seen_ids.add(str(out["annotation_id"]))
            out["extracted_at"] = datetime.now(UTC).isoformat()
            emitted += 1
            yield out

    duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    corpus_sha = hashlib.sha256("|".join(paper_hashes).encode("utf-8")).hexdigest()
    try:
        RunLineageRecorder().record_file_processing(
            pipeline_stage="dlt_zotero_highlights",
            source_path=str(resolved_base),
            source_sha256=corpus_sha,
            status="completed",
            jurisdiction="IE",
            subject_slug="zotero_research",
            converter_or_structured_fn="dlt_sources.raw_files.zotero.zotero_highlights",
            duration_ms=duration_ms,
            output_table="leabharlann_zotero.zotero_highlights",
            rows_emitted=emitted,
        )
    except Exception as exc:
        logger.warning("dlt_zotero_highlights_lineage_failed", error=str(exc))


@dlt.resource(
    name="zotero_highlights",
    write_disposition="merge",
    primary_key="annotation_id",
)
def zotero_highlights(
    base_path: str | Path = DEFAULT_ZOTERO_ROOT,
    zotero_sqlite_path: str | Path | None = None,
    max_files: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Highlighted text spans & reader notes across Zotero PDFs + optional read-only `zotero.sqlite`."""
    yield from _iter_zotero_highlights(
        base_path=base_path,
        zotero_sqlite_path=zotero_sqlite_path,
        max_files=max_files,
    )


# ============================================================================
# DLT source
# ============================================================================


@dlt.source(name="leabharlann_zotero")
def zotero_source(
    base_path: str | Path = DEFAULT_ZOTERO_ROOT,
    max_files: int | None = None,
    include_extraction: bool = True,
    zotero_sqlite_path: str | Path | None = None,
):
    """
    DLT source for `leabharlann/zotero/`.

    Skips the `_.pdf` empty placeholder that Zotero uses as a directory
    marker and enriches every PDF row with `MANIFEST.tsv` `storage_key`,
    `original_zotero_name`, and `sha256`.
    """
    resolved_base = Path(base_path)
    grammar = _zotero_grammar(resolved_base)

    @dlt.resource(
        name="all_documents",
        write_disposition="merge",
        primary_key=["file_hash"],
        columns={
            "account": {"partition": True},
        },
    )
    def all_documents() -> Iterator[dict[str, Any]]:
        """All Zotero PDFs enriched with MANIFEST.tsv + arxiv_id + duplicate marker + title guess."""
        yield from _iter_zotero_documents(base_path=resolved_base, max_files=max_files)

    @dlt.resource(
        name="pdf_documents",
        write_disposition="merge",
        primary_key=["file_hash"],
    )
    def pdf_documents() -> Iterator[dict[str, Any]]:
        """Zotero PDFs with pymupdf text extraction."""
        for row in _iter_zotero_documents(base_path=resolved_base, max_files=max_files):
            if include_extraction:
                row = extract_content(row, resolved_base, grammar)
            yield row

    @dlt.resource(
        name="arxiv_papers",
        write_disposition="merge",
        primary_key=["file_hash"],
    )
    def arxiv_papers() -> Iterator[dict[str, Any]]:
        """Subset of `all_documents` where the filename matches an arXiv ID pattern."""
        for row in _iter_zotero_documents(base_path=resolved_base, max_files=max_files):
            if row.get("arxiv_id") is not None:
                yield row

    @dlt.resource(
        name="zotero_highlights",
        write_disposition="merge",
        primary_key="annotation_id",
    )
    def source_zotero_highlights() -> Iterator[dict[str, Any]]:
        """Highlighted spans & annotations across the Zotero PDF library."""
        yield from _iter_zotero_highlights(
            base_path=resolved_base,
            zotero_sqlite_path=zotero_sqlite_path,
            max_files=max_files,
        )

    return all_documents, pdf_documents, arxiv_papers, source_zotero_highlights


def _extract_text_from_pdf(path: Path, max_chars: int = 50_000) -> str:
    """Best-effort text extraction via pymupdf (graceful if missing)."""
    try:
        import pymupdf  # type: ignore[import-not-found]

        with pymupdf.open(str(path)) as doc:
            parts: list[str] = []
            total = 0
            for page in doc:
                text = page.get_text() or ""
                if not text:
                    continue
                if total + len(text) > max_chars:
                    text = text[: max_chars - total]
                parts.append(text)
                total += len(text)
                if total >= max_chars:
                    break
        return "\n\n".join(parts)
    except (ImportError, OSError, ValueError, RuntimeError) as e:
        logger.debug("pymupdf_zotero_extract_failed", path=str(path), error=str(e))
        return ""


def _structured_extract_zotero(
    pdf_text: str,
    file_name: str,
    arxiv_id: str | None,
) -> dict[str, Any]:
    """Invoke `b.ExtractZoteroMetadata` and serialise the result. Graceful if missing."""
    try:
        from schemas_src import extractors as b  # type: ignore[import-not-found]
    except ImportError:
        return {"status": "skipped_no_client", "result": None}

    try:
        result = b.ExtractZoteroMetadata(
            pdf_text=pdf_text[:30_000],
            file_name=file_name,
            arxiv_id=arxiv_id,
        )
        if hasattr(result, "model_dump"):
            return {"status": "success", "result": result.model_dump()}
        return {"status": "success", "result": result}
    except Exception as e:
        logger.warning(
            "zotero_structured_extraction_failed",
            file_name=file_name,
            arxiv_id=arxiv_id,
            error=str(e),
        )
        return {"status": "error", "error": str(e)}


@dlt.resource(
    name="arxiv_papers_structured",
    write_disposition="merge",
    primary_key=["file_hash", "structured_function"],
)
def arxiv_papers_structured(
    base_path: str | Path = DEFAULT_ZOTERO_ROOT,
    max_files: int | None = None,
) -> Any:
    """Pydantic v2-extracted `ZoteroPaper` rows across 100% of Zotero PDFs (arXiv + author-year)."""
    resolved_base = Path(base_path)
    if not resolved_base.exists():
        return
    for row in _iter_zotero_documents(base_path=resolved_base, max_files=max_files):
        arxiv_id = row.get("arxiv_id")
        file_path = Path(row["file_path"])
        text = _extract_text_from_pdf(file_path)
        if not text:
            continue
        result = _structured_extract_zotero(text, file_path.name, arxiv_id)
        if result["status"] != "success" or not result["result"]:
            continue
        zotero_paper = result["result"]
        if hasattr(zotero_paper, "model_dump"):
            zotero_paper = zotero_paper.model_dump()
        if not isinstance(zotero_paper, dict):
            continue
        authors = zotero_paper.get("authors", [])
        if not isinstance(authors, list):
            authors = []
        author_names = [
            a.get("name", "") if isinstance(a, dict) else str(a) for a in authors
        ]
        yield {
            "file_hash": row["file_hash"],
            "sha256": row.get("sha256", row["file_hash"]),
            "storage_key": row.get("storage_key", ""),
            "original_zotero_name": row.get("original_zotero_name", row["file_name"]),
            "filename": row["file_name"],
            "structured_function": "ExtractZoteroMetadata",
            "paper_kind": zotero_paper.get("paper_kind", "OTHER"),
            "arxiv_id": zotero_paper.get("arxiv_id", arxiv_id),
            "doi": zotero_paper.get("doi"),
            "title": zotero_paper.get("title", ""),
            "authors": author_names,
            "year": zotero_paper.get("year"),
            "abstract": zotero_paper.get("abstract"),
            "venue": zotero_paper.get("venue"),
            "irish_relevant": zotero_paper.get("irish_relevant", False),
            "htr_relevant": zotero_paper.get("htr_relevant", False),
            "confidence": zotero_paper.get("confidence", 0.0),
            "extracted_at": datetime.now(UTC).isoformat(),
        }


def create_zotero_pipeline(
    destination: str = "duckdb",
    dataset_name: str = "leabharlann_zotero",
) -> dlt.Pipeline:
    return dlt.pipeline(
        pipeline_name="leabharlann_zotero_pipeline",
        destination=destination,
        dataset_name=dataset_name,
    )


__all__ = [
    "DEFAULT_ZOTERO_ROOT",
    "_extract_arxiv_id",
    "_extract_duplicate_marker",
    "_extract_title_guess",
    "_iter_zotero_documents",
    "arxiv_papers_structured",
    "create_zotero_pipeline",
    "zotero_highlights",
    "zotero_source",
]
