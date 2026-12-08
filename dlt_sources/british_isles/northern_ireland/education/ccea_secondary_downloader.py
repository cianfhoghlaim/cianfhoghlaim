"""Northern Ireland English-Medium Post-Primary (CCEA KS3, GCSE, GCE A-Level & DENI) Scraper & PDF Downloader.

Populates `/Users/cianmacandeisigh/dev/stedding/downloads/british_isles/northern_ireland/`
(symlinked at `<repo>/downloads/british_isles/northern_ireland/`), extracts Markdown
sidecars via `LazyPDFFactory` (`docling-serve` -> `pymupdf4llm` -> `pypdf`) so CocoIndex
indexes all downloaded PDFs into LanceDB, and yields structured `@dlt.resource` rows into DuckLake.

Priority order:
1. CCEA KS3 Language and Literacy (English), GCSE English Language (2017), GCSE English Literature (2017),
   GCE AS & A-Level English Literature (2016)
2. Core English-medium CCEA GCSE & GCE A-Level subjects (Mathematics, Further Mathematics, Biology,
   Chemistry, Physics, Digital Technology, History, Geography, Business Studies, Economics, Art & Design,
   Music, Modern Languages, Irish)
3. Department of Education Northern Ireland (`education-ni.gov.uk`) post-primary circulars & guidance.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import dlt
import httpx

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[4]
NI_DOWNLOAD_ROOT = REPO_ROOT / "downloads" / "british_isles" / "northern_ireland"

# Canonical CCEA & DENI English-medium secondary targets (English priority first, then full post-primary core)
NI_SECONDARY_TARGETS: list[dict[str, str]] = [
    # --- Priority 1: English Language, English Literature & KS3 Language and Literacy ---
    {
        "stage": "ks3",
        "subject": "language_and_literacy",
        "board": "ccea",
        "title": "NI Key Stage 3 Language and Literacy (English)",
        "url": "https://ccea.org.uk/key-stage-3/curriculum/language-and-literacy",
    },
    {
        "stage": "gcse",
        "subject": "english_language",
        "board": "ccea",
        "title": "CCEA GCSE English Language (2017)",
        "url": "https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-english-language-2017",
    },
    {
        "stage": "gcse",
        "subject": "english_literature",
        "board": "ccea",
        "title": "CCEA GCSE English Literature (2017)",
        "url": "https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-english-literature-2017",
    },
    {
        "stage": "a_level",
        "subject": "english_literature",
        "board": "ccea",
        "title": "CCEA GCE AS & A-Level English Literature (2016)",
        "url": "https://ccea.org.uk/post-16/gce/subjects/gce-english-literature-2016",
    },
    # --- Priority 2: Core English-medium CCEA KS3, GCSE & GCE A-Level subjects ---
    {
        "stage": "ks3",
        "subject": "mathematics_and_numeracy",
        "board": "ccea",
        "title": "NI Key Stage 3 Mathematics and Numeracy",
        "url": "https://ccea.org.uk/key-stage-3/curriculum/mathematics-and-numeracy",
    },
    {
        "stage": "ks3",
        "subject": "science_and_technology",
        "board": "ccea",
        "title": "NI Key Stage 3 Science and Technology",
        "url": "https://ccea.org.uk/key-stage-3/curriculum/science-and-technology",
    },
    {
        "stage": "ks3",
        "subject": "environment_and_society",
        "board": "ccea",
        "title": "NI Key Stage 3 Environment and Society (History & Geography)",
        "url": "https://ccea.org.uk/key-stage-3/curriculum/environment-and-society",
    },
    {
        "stage": "gcse",
        "subject": "mathematics",
        "board": "ccea",
        "title": "CCEA GCSE Mathematics (2017)",
        "url": "https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-mathematics-2017",
    },
    {
        "stage": "gcse",
        "subject": "further_mathematics",
        "board": "ccea",
        "title": "CCEA GCSE Further Mathematics (2017)",
        "url": "https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-further-mathematics-2017",
    },
    {
        "stage": "gcse",
        "subject": "biology",
        "board": "ccea",
        "title": "CCEA GCSE Biology (2017)",
        "url": "https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-biology-2017",
    },
    {
        "stage": "gcse",
        "subject": "chemistry",
        "board": "ccea",
        "title": "CCEA GCSE Chemistry (2017)",
        "url": "https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-chemistry-2017",
    },
    {
        "stage": "gcse",
        "subject": "physics",
        "board": "ccea",
        "title": "CCEA GCSE Physics (2017)",
        "url": "https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-physics-2017",
    },
    {
        "stage": "gcse",
        "subject": "digital_technology",
        "board": "ccea",
        "title": "CCEA GCSE Digital Technology (2017)",
        "url": "https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-digital-technology-2017",
    },
    {
        "stage": "gcse",
        "subject": "history",
        "board": "ccea",
        "title": "CCEA GCSE History (2017)",
        "url": "https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-history-2017",
    },
    {
        "stage": "gcse",
        "subject": "geography",
        "board": "ccea",
        "title": "CCEA GCSE Geography (2017)",
        "url": "https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-geography-2017",
    },
    {
        "stage": "gcse",
        "subject": "business_studies",
        "board": "ccea",
        "title": "CCEA GCSE Business Studies (2017)",
        "url": "https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-business-studies-2017",
    },
    {
        "stage": "a_level",
        "subject": "mathematics",
        "board": "ccea",
        "title": "CCEA GCE Mathematics (2018)",
        "url": "https://ccea.org.uk/post-16/gce/subjects/gce-mathematics-2018",
    },
    {
        "stage": "a_level",
        "subject": "biology",
        "board": "ccea",
        "title": "CCEA GCE Biology (2016)",
        "url": "https://ccea.org.uk/post-16/gce/subjects/gce-biology-2016",
    },
    {
        "stage": "a_level",
        "subject": "chemistry",
        "board": "ccea",
        "title": "CCEA GCE Chemistry (2016)",
        "url": "https://ccea.org.uk/post-16/gce/subjects/gce-chemistry-2016",
    },
    {
        "stage": "a_level",
        "subject": "physics",
        "board": "ccea",
        "title": "CCEA GCE Physics (2016)",
        "url": "https://ccea.org.uk/post-16/gce/subjects/gce-physics-2016",
    },
    {
        "stage": "a_level",
        "subject": "digital_technology",
        "board": "ccea",
        "title": "CCEA GCE Digital Technology (2016)",
        "url": "https://ccea.org.uk/post-16/gce/subjects/gce-digital-technology-2016",
    },
    {
        "stage": "a_level",
        "subject": "history",
        "board": "ccea",
        "title": "CCEA GCE History (2016)",
        "url": "https://ccea.org.uk/post-16/gce/subjects/gce-history-2016",
    },
    {
        "stage": "a_level",
        "subject": "geography",
        "board": "ccea",
        "title": "CCEA GCE Geography (2016)",
        "url": "https://ccea.org.uk/post-16/gce/subjects/gce-geography-2016",
    },
    {
        "stage": "deni_circulars",
        "subject": "post_primary_policy",
        "board": "deni",
        "title": "Department of Education NI Post-Primary Circulars & Curriculum Guidance",
        "url": "https://www.education-ni.gov.uk/publications/type/circulars",
    },
]

_HREF_PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf(?:\?[^"\']*)?)["\']', re.IGNORECASE)
_HEADERS = {
    "User-Agent": "Cianfhoghlaim-Educational-Research-Lakehouse/1.0 (+https://cianfhoghlaim.ie; OGL-3.0 public curriculum indexing)"
}


def _classify_doc_kind(filename_or_url: str) -> str:
    low = filename_or_url.lower()
    if any(k in low for k in ("mark-scheme", "mark_scheme", "marking", "ms_", "-ms-")):
        return "mark_scheme"
    if any(k in low for k in ("past-paper", "question-paper", "specimen", "sam", "paper-", "unit-")):
        return "exam_paper"
    if any(k in low for k in ("examiner", "chief-examiner", "report")):
        return "examiner_report"
    if "circular" in low:
        return "circular"
    return "specification"


def _safe_filename(url: str) -> str:
    parsed = urlparse(url)
    name = Path(parsed.path).name or "document.pdf"
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    return name


def _convert_pdf_to_markdown(pdf_path: Path) -> tuple[str, str, int]:
    """Convert downloaded PDF using LazyPDFFactory (docling-serve -> pymupdf4llm -> pypdf)."""
    from meaisinfhoghlaim.document_factory.base import DocumentSource
    from meaisinfhoghlaim.document_factory.pdf_factory import LazyPDFFactory

    factory = LazyPDFFactory()
    converter = factory.get_best_converter(pdf_path, DocumentSource.CCEA)
    if converter is not None:
        try:
            res = asyncio.run(converter.extract(pdf_path))
            if res.success and res.content_text.strip():
                return res.content_text, res.extractor_used or converter.name, res.pages_extracted
        except RuntimeError:
            pass
        except Exception as exc:
            logger.debug("LazyPDFFactory converter %s fallback on %s: %s", converter.name, pdf_path.name, exc)

    try:
        import pymupdf4llm
        import pymupdf

        doc = pymupdf.open(str(pdf_path))
        pages = len(doc)
        doc.close()
        return pymupdf4llm.to_markdown(str(pdf_path)), "pymupdf4llm", pages
    except Exception:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        return "\n\n".join((p.extract_text() or "") for p in reader.pages), "pypdf", len(reader.pages)


def _fetch_html_with_crawl4ai_or_httpx(client: httpx.Client, url: str) -> tuple[str, str]:
    """Try local Crawl4AI (:11235) first for JS-hydrated CCEA tabs, falling back to direct httpx."""
    crawl4ai_url = os.getenv("CRAWL4AI_URL", "http://127.0.0.1:11235").rstrip("/")
    try:
        r = client.post(
            f"{crawl4ai_url}/md",
            json={"url": url, "f": "fit"},
            timeout=15.0,
        )
        if r.status_code == 200:
            data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"markdown": r.text}
            md = data.get("markdown") or ""
            raw_resp = client.get(url, headers=_HEADERS, follow_redirects=True, timeout=20.0)
            return raw_resp.text, md
    except Exception:
        pass

    resp = client.get(url, headers=_HEADERS, follow_redirects=True, timeout=25.0)
    resp.raise_for_status()
    html = resp.text
    # Extract clean text summary from HTML
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()
    text_md = soup.get_text("\n", strip=True)
    return html, text_md


def download_and_extract_ni_secondary_corpus(
    max_pdfs_per_subject: int = 4,
    subjects_filter: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Download CCEA & DENI pages + PDFs into downloads/british_isles/northern_ireland/ and extract Markdown sidecars."""
    NI_DOWNLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    now = datetime.now(UTC).isoformat()

    with httpx.Client(headers=_HEADERS, follow_redirects=True, timeout=30.0) as client:
        for target in NI_SECONDARY_TARGETS:
            subj = target["subject"]
            if subjects_filter and subj not in subjects_filter:
                continue
            stage = target["stage"]
            board = target["board"]
            url = target["url"]
            target_dir = NI_DOWNLOAD_ROOT / stage / subj
            target_dir.mkdir(parents=True, exist_ok=True)

            try:
                html, page_md = _fetch_html_with_crawl4ai_or_httpx(client, url)
            except Exception as exc:
                logger.warning("NI target fetch warning (%s): %s", url, exc)
                continue

            # Persist subject overview markdown + scrape metadata JSON for CocoIndex LanceDB indexing
            overview_md_path = target_dir / f"{stage}_{subj}_overview.md"
            overview_content = f"# {target['title']}\n\n- **Source**: {url}\n- **Stage**: {stage}\n- **Board**: {board}\n\n{page_md[:25000]}\n"
            overview_md_path.write_text(overview_content, encoding="utf-8")
            page_sha = hashlib.sha256(overview_content.encode("utf-8")).hexdigest()

            records.append(
                {
                    "document_id": f"ni_{stage}_{subj}_overview_{page_sha[:12]}",
                    "jurisdiction": "northern_ireland",
                    "stage": stage,
                    "subject": subj,
                    "board": board,
                    "language": "en",
                    "doc_kind": "curriculum_overview",
                    "title": target["title"],
                    "source_url": url,
                    "local_path": str(overview_md_path.relative_to(REPO_ROOT)),
                    "sha256": page_sha,
                    "extractor_used": "crawl4ai_html",
                    "page_count": 1,
                    "content_excerpt": page_md[:4000],
                    "ingested_at": now,
                }
            )

            # Discover & prioritize PDFs (specifications -> past papers -> mark schemes -> circulars)
            raw_links = [urljoin(url, m.group(1)) for m in _HREF_PDF_RE.finditer(html)]
            seen_urls: set[str] = set()
            deduped_links: list[str] = []
            for lk in raw_links:
                clean_lk = lk.split("#")[0]
                if clean_lk not in seen_urls:
                    seen_urls.add(clean_lk)
                    deduped_links.append(clean_lk)

            # Give English Language & Literature higher PDF cap (up to 8 PDFs each)
            cap = max(max_pdfs_per_subject, 8) if "english" in subj or "literacy" in subj else max_pdfs_per_subject
            for pdf_url in deduped_links[:cap]:
                fname = _safe_filename(pdf_url)
                pdf_path = target_dir / fname
                try:
                    if not pdf_path.exists() or pdf_path.stat().st_size < 512:
                        pr = client.get(pdf_url, timeout=45.0)
                        pr.raise_for_status()
                        if not pr.content.startswith(b"%PDF"):
                            continue
                        pdf_path.write_bytes(pr.content)
                    pdf_bytes = pdf_path.read_bytes()
                    pdf_sha = hashlib.sha256(pdf_bytes).hexdigest()
                    md_sidecar = pdf_path.with_suffix(".md")
                    meta_sidecar = pdf_path.with_suffix(".json")
                    if md_sidecar.exists() and md_sidecar.stat().st_size > 80:
                        md_text = md_sidecar.read_text(encoding="utf-8")
                        extractor_used = "cached_md"
                        pages = 0
                    else:
                        md_text, extractor_used, pages = _convert_pdf_to_markdown(pdf_path)
                        if md_text.strip():
                            md_sidecar.write_text(
                                f"# {target['title']} — {fname}\n\nSource: {pdf_url}\n\n{md_text}",
                                encoding="utf-8",
                            )
                    doc_kind = _classify_doc_kind(f"{fname} {pdf_url}")
                    row = {
                        "document_id": f"ni_{stage}_{subj}_{pdf_sha[:16]}",
                        "jurisdiction": "northern_ireland",
                        "stage": stage,
                        "subject": subj,
                        "board": board,
                        "language": "en",
                        "doc_kind": doc_kind,
                        "title": f"{target['title']} ({fname})",
                        "source_url": pdf_url,
                        "local_path": str(pdf_path.relative_to(REPO_ROOT)),
                        "sha256": pdf_sha,
                        "extractor_used": extractor_used,
                        "page_count": pages,
                        "content_excerpt": md_text[:4000],
                        "ingested_at": now,
                    }
                    meta_sidecar.write_text(json.dumps(row, indent=2), encoding="utf-8")
                    records.append(row)
                except Exception as exc:
                    logger.warning("Failed downloading/extracting NI PDF %s: %s", pdf_url, exc)

    return records


@dlt.resource(
    name="ni_secondary_documents",
    table_name="ni_secondary_documents",
    write_disposition="merge",
    primary_key=["document_id"],
    standalone=True,
)
def ni_secondary_documents(max_pdfs_per_subject: int = 4) -> Iterator[dict[str, Any]]:
    """DLT resource yielding downloaded & extracted Northern Ireland English-medium post-primary documents."""
    yield from download_and_extract_ni_secondary_corpus(max_pdfs_per_subject=max_pdfs_per_subject)


@dlt.source(name="ccea_secondary_corpus")
def ccea_secondary_corpus_source(max_pdfs_per_subject: int = 4) -> list[Any]:
    return [ni_secondary_documents(max_pdfs_per_subject=max_pdfs_per_subject)]
