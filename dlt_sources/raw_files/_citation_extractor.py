"""Citation & Works-Cited bibliography extractor for Gemini Deep Research exports.

Supports `.docx`, `.pdf`, and `.md` exports from Google Docs / Gemini Deep Research:
  1. DOCX `<w:hyperlink>` targets from `word/_rels/document.xml.rels` with anchor & heading.
  2. PyMuPDF link annotations across ALL PDF pages.
  3. Numbered `Works cited` / `References` plain-text bibliographies (`1. Title, https://...`),
     including automatic re-joining of PDF soft-wrapped URLs split across line breaks.
  4. Inline Markdown `[anchor](url)` and `Source: https://...` citations.

Tolerant of files without citations (never raises; returns empty lists).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import structlog

logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class CitedUrl:
    """One citation extracted from a Gemini Deep Research document."""

    url: str
    anchor_text: str = ""
    source: str = ""  # "docx_hyperlink" | "pymupdf_link" | "works_cited_numbered" | "markdown_inline"
    section_heading: str = ""
    citation_number: int | None = None
    page_number: int | None = None
    link_bbox: tuple[float, float, float, float] | None = None

    @property
    def host(self) -> str:
        try:
            return (urlparse(self.url).hostname or "").lower()
        except ValueError:
            return ""


_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^\s)]+)\)")
_BARE_URL_RE = re.compile(r"(?<![\(\[])(https?://[^\s\)\],;\"'<>]+)")
_SOURCE_LINE_RE = re.compile(r"(?:^|\n)\s*Source:\s*(https?://\S+)", re.IGNORECASE)
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)
_WORKS_CITED_SPLIT_RE = re.compile(
    r"(?:^|\n)\s*(?:#{1,6}\s*)?(?:Works\s+cited|References)\s*(?:\n|$)",
    re.IGNORECASE,
)
# Matches numbered bibliography items: `12. Title text, https://...`
_NUMBERED_CITE_RE = re.compile(
    r"(?:^|\s)(\d{1,3})\.\s+([^0-9\n][^\n]*?)(?=(?:\s+\d{1,3}\.\s+)|\Z)",
    re.DOTALL,
)


def _clean_url(raw_url: str) -> str:
    return raw_url.rstrip(".,;:)]}>\"'")


def _rejoin_wrapped_pdf_urls(text: str) -> str:
    """Re-join URLs soft-wrapped across PDF line breaks inside `Works cited`.

    Google Docs PDF export wraps long URLs across lines without hyphens, e.g.:
        https://github.com/cianfhoghlaim/blob/main/indexing-and-cogniti
        on/spec.md 42. Next title...
    """
    lines = text.splitlines()
    joined: list[str] = []
    in_url = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            in_url = False
            joined.append("")
            continue
        # If previous line ended inside an http(s) URL and this line doesn't start
        # a new numbered entry, glue continuation fragment directly onto the URL.
        if (
            in_url
            and joined
            and not re.match(r"^\d{1,3}\.\s+", stripped)
            and not stripped.lower().startswith("http")
        ):
            first_token, *rest = stripped.split(" ", 1)
            joined[-1] = joined[-1] + first_token
            if rest:
                joined[-1] = joined[-1] + " " + rest[0]
            in_url = bool(re.search(r"https?://\S+$", joined[-1]))
        else:
            joined.append(stripped)
            in_url = bool(re.search(r"https?://\S+$", stripped))
    return "\n".join(joined)


def _extract_works_cited_entries(text: str) -> list[CitedUrl]:
    """Parse Gemini Deep Research's numbered `Works cited` section."""
    parts = _WORKS_CITED_SPLIT_RE.split(text)
    if len(parts) < 2:
        return []
    tail = _rejoin_wrapped_pdf_urls(parts[-1])
    # Collapse single newlines into spaces so numbered items parse cleanly
    flat = re.sub(r"\s+", " ", tail).strip()
    out: list[CitedUrl] = []
    seen: set[str] = set()

    for m in _NUMBERED_CITE_RE.finditer(flat):
        num = int(m.group(1))
        entry = m.group(2).strip()
        url_match = _BARE_URL_RE.search(entry)
        if not url_match:
            continue
        url = _clean_url(url_match.group(1))
        if url in seen:
            continue
        seen.add(url)
        title = entry[: url_match.start()].strip(" ,:-—–")  # noqa: RUF001
        out.append(
            CitedUrl(
                url=url,
                anchor_text=title[:240],
                source="works_cited_numbered",
                section_heading="Works cited",
                citation_number=num,
            )
        )
    return out


def _extract_markdown_citations(text: str) -> list[CitedUrl]:
    """Extract URLs from Markdown links, `Source:` lines, and bare URLs."""
    out: list[CitedUrl] = []
    seen: set[str] = set()
    for match in _MD_LINK_RE.finditer(text):
        url = _clean_url(match.group(2))
        if url not in seen:
            seen.add(url)
            out.append(
                CitedUrl(
                    url=url,
                    anchor_text=match.group(1).strip(),
                    source="markdown_inline",
                )
            )
    for match in _SOURCE_LINE_RE.finditer(text):
        url = _clean_url(match.group(1))
        if url not in seen:
            seen.add(url)
            out.append(CitedUrl(url=url, anchor_text="", source="markdown_inline"))
    for match in _BARE_URL_RE.finditer(text):
        url = _clean_url(match.group(1))
        if url not in seen:
            seen.add(url)
            out.append(CitedUrl(url=url, anchor_text="", source="markdown_inline"))
    return out


def _extract_pymupdf_links(path: Path) -> list[CitedUrl]:
    """Extract all HTTP(S) URI link annotations across every PDF page."""
    try:
        import pymupdf  # type: ignore[import-untyped]
    except ImportError:
        return []

    out: list[CitedUrl] = []
    try:
        doc = pymupdf.open(str(path))
        for page in doc:
            pw = float(page.rect.width or 1.0)
            ph = float(page.rect.height or 1.0)
            for link in page.get_links():
                uri = link.get("uri")
                if not uri or not (uri.startswith("http://") or uri.startswith("https://")):
                    continue
                rect = link.get("from")
                norm_bbox = (
                    (
                        round(max(0.0, min(1.0, rect.x0 / pw)), 5),
                        round(max(0.0, min(1.0, rect.y0 / ph)), 5),
                        round(max(0.0, min(1.0, rect.x1 / pw)), 5),
                        round(max(0.0, min(1.0, rect.y1 / ph)), 5),
                    )
                    if rect is not None
                    else None
                )
                out.append(
                    CitedUrl(
                        url=_clean_url(uri),
                        anchor_text="",
                        source="pymupdf_link",
                        page_number=int(page.number) + 1,
                        link_bbox=norm_bbox,
                    )
                )
        doc.close()
    except (OSError, ValueError, RuntimeError) as exc:
        logger.debug("pymupdf_link_extract_failed", path=str(path), error=str(exc))
    return out


def _extract_first_heading_from_text(text: str) -> str:
    match = _HEADING_RE.search(text[:2000])
    if match:
        return match.group(2).strip()
    for line in text[:1200].splitlines():
        cleaned = line.strip()
        if len(cleaned) >= 10:
            return cleaned[:180]
    return ""


def extract_citations(path: Path) -> dict[str, Any]:
    """Extract citations + first heading from a Gemini `.docx`, `.pdf`, or `.md` export."""
    path = Path(path)
    if not path.exists():
        return {
            "first_page_heading": "",
            "cited_urls": [],
            "citation_count": 0,
            "status": "error",
            "error": f"file not found: {path}",
        }

    suffix = path.suffix.lower()
    full_text = ""
    structural_links: list[CitedUrl] = []

    if suffix == ".docx":
        from meaisinfhoghlaim.document_factory.converters.docx_converter import (
            DocxConverter,
        )

        res = DocxConverter().extract_sync(path)
        if res.success:
            full_text = res.content_text
            for h in res.metadata.get("hyperlinks", []):
                url = _clean_url(h.get("url", ""))
                if url.startswith(("http://", "https://")):
                    structural_links.append(
                        CitedUrl(
                            url=url,
                            anchor_text=h.get("anchor_text", ""),
                            source="docx_hyperlink",
                            section_heading=h.get("section_heading", ""),
                        )
                    )
    elif suffix == ".pdf":
        structural_links = _extract_pymupdf_links(path)
        try:
            import pymupdf  # type: ignore[import-untyped]

            doc = pymupdf.open(str(path))
            full_text = "\n\n".join((page.get_text() or "") for page in doc)
            doc.close()
        except (ImportError, OSError, ValueError, RuntimeError) as exc:
            logger.debug("pdf_citation_text_failed", path=str(path), error=str(exc))
    else:
        full_text = path.read_text(encoding="utf-8", errors="replace")

    works_cited = _extract_works_cited_entries(full_text)
    inline_links = _extract_markdown_citations(_rejoin_wrapped_pdf_urls(full_text))
    heading = _extract_first_heading_from_text(full_text)

    # Merge deduplicated by URL (priority: docx_hyperlink / works_cited_numbered > pymupdf_link > markdown_inline)
    merged: dict[str, CitedUrl] = {}
    for c in inline_links:
        merged.setdefault(c.url, c)
    for c in structural_links:
        merged[c.url] = c
    for c in works_cited:
        existing = merged.get(c.url)
        if existing is None or not existing.anchor_text:
            merged[c.url] = c

    return {
        "first_page_heading": heading,
        "cited_urls": list(merged.values()),
        "citation_count": len(merged),
        "status": "success",
    }


__all__ = [
    "CitedUrl",
    "extract_citations",
]
