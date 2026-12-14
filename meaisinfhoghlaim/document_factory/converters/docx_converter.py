"""High-fidelity `.docx` → Markdown converter for Google Docs / Gemini Deep Research exports.

Preserves:
  1. Interleaved paragraphs and Word tables (`<w:tbl>`) in exact document order
     rendered as clean GitHub-Flavored Markdown tables.
  2. Heading hierarchy (`Title`, `Heading1`..`Heading6`) with per-section paths.
  3. Relationship hyperlinks (`word/_rels/document.xml.rels`) with anchor text
     and governing section heading.
  4. Embedded `word/media/*` image manifests (optionally extracted to a local
     gitignored cache directory).
  5. Cleanup of Google Docs / Gemini Deep Research export span artifacts such as
     `[span_232](start_span)[span_232](end_span)`.
"""
from __future__ import annotations

import hashlib
import re
import time
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from ..base import DocumentConverter, DocumentFormat, ExtractionResult

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_NS = {"w": W_NS, "r": R_NS}

_SPAN_ARTIFACT_RE = re.compile(
    r"\[span_\d+\]\((?:start|end)_span\)",
    flags=re.IGNORECASE,
)
_HEADING_STYLE_RE = re.compile(r"heading\s*([1-6])", flags=re.IGNORECASE)


@dataclass(frozen=True)
class DocxHyperlink:
    """One hyperlink resolved from `word/_rels/document.xml.rels`."""

    url: str
    anchor_text: str
    section_heading: str


@dataclass(frozen=True)
class DocxSection:
    """One heading-scoped section in a Word document."""

    section_index: int
    heading_level: int
    heading_path: str
    title: str
    markdown_body: str
    has_table: bool


def clean_google_docs_artifacts(text: str) -> str:
    """Strip Gemini/Google Docs `[span_N](start_span)` export tags and tidy spacing."""
    cleaned = _SPAN_ARTIFACT_RE.sub("", text)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


def _load_hyperlink_rels(zf: zipfile.ZipFile) -> dict[str, str]:
    rels: dict[str, str] = {}
    rels_name = "word/_rels/document.xml.rels"
    if rels_name not in zf.namelist():
        return rels
    root = ET.fromstring(zf.read(rels_name))
    for rel in root:
        rel_type = rel.attrib.get("Type", "")
        if "hyperlink" in rel_type:
            rid = rel.attrib.get("Id", "")
            target = rel.attrib.get("Target", "")
            if rid and target:
                rels[rid] = target
    return rels


def _extract_paragraph_text_and_links(
    para_el: ET.Element,
    rels: dict[str, str],
    current_heading: str,
) -> tuple[str, list[DocxHyperlink]]:
    """Render a `<w:p>` element to clean Markdown text while collecting hyperlinks."""
    parts: list[str] = []
    found_links: list[DocxHyperlink] = []

    for child in para_el:
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "hyperlink":
            rid = child.attrib.get(f"{{{R_NS}}}id", "")
            url = rels.get(rid, "")
            anchor = clean_google_docs_artifacts(
                "".join(t.text or "" for t in child.findall(".//w:t", _NS))
            )
            if url:
                found_links.append(
                    DocxHyperlink(
                        url=url,
                        anchor_text=anchor,
                        section_heading=current_heading,
                    )
                )
                parts.append(f"[{anchor}]({url})" if anchor else url)
            elif anchor:
                parts.append(anchor)
        elif tag == "r":
            txt = "".join(t.text or "" for t in child.findall(".//w:t", _NS))
            if txt:
                parts.append(txt)
        else:
            txt = "".join(t.text or "" for t in child.findall(".//w:t", _NS))
            if txt:
                parts.append(txt)

    return clean_google_docs_artifacts("".join(parts)), found_links


def _detect_heading_level(para_el: ET.Element) -> int:
    style_el = para_el.find(".//w:pStyle", _NS)
    if style_el is None:
        return 0
    val = style_el.attrib.get(f"{{{W_NS}}}val", "")
    if val.lower() == "title":
        return 1
    m = _HEADING_STYLE_RE.search(val)
    if m:
        return int(m.group(1))
    return 0


def _render_table_markdown(
    tbl_el: ET.Element,
    rels: dict[str, str],
    current_heading: str,
) -> tuple[str, list[DocxHyperlink]]:
    """Render a `<w:tbl>` element as a clean GFM Markdown table."""
    rows_text: list[list[str]] = []
    links: list[DocxHyperlink] = []

    for tr in tbl_el.findall("./w:tr", _NS):
        cells: list[str] = []
        for tc in tr.findall("./w:tc", _NS):
            cell_paras: list[str] = []
            for p in tc.findall(".//w:p", _NS):
                ptxt, plinks = _extract_paragraph_text_and_links(p, rels, current_heading)
                links.extend(plinks)
                if ptxt:
                    cell_paras.append(ptxt)
            cell_str = " ".join(cell_paras).replace("|", "\\|").replace("\n", " ").strip()
            cells.append(cell_str)
        if any(cells):
            rows_text.append(cells)

    if not rows_text:
        return "", links

    max_cols = max(len(r) for r in rows_text)
    normalized = [r + [""] * (max_cols - len(r)) for r in rows_text]
    header = "| " + " | ".join(normalized[0]) + " |"
    sep = "| " + " | ".join("---" for _ in range(max_cols)) + " |"
    body = ["| " + " | ".join(r) + " |" for r in normalized[1:]]
    return "\n".join([header, sep, *body]), links


class DocxConverter(DocumentConverter):
    """Zero-external-binary `.docx` → Markdown + tables + citations + media converter."""

    @property
    def name(self) -> str:
        return "docx"

    @property
    def available(self) -> bool:
        return True  # Uses Python stdlib zipfile + xml.etree.ElementTree

    @property
    def supported_formats(self) -> list[DocumentFormat]:
        return [DocumentFormat.DOCX]

    def extract_sync(
        self,
        file_path: Path,
        *,
        media_output_dir: Path | None = None,
    ) -> ExtractionResult:
        """Synchronous `.docx` extraction preserving paragraphs, tables, headings, links & media."""
        t0 = time.perf_counter()
        path = Path(file_path)
        if not path.exists():
            return ExtractionResult(
                success=False,
                extractor_used=self.name,
                error_message=f"File not found: {path}",
            )

        try:
            with zipfile.ZipFile(path, "r") as zf:
                names = zf.namelist()
                if "word/document.xml" not in names:
                    return ExtractionResult(
                        success=False,
                        extractor_used=self.name,
                        error_message="Invalid DOCX: missing word/document.xml",
                    )

                rels = _load_hyperlink_rels(zf)
                root = ET.fromstring(zf.read("word/document.xml"))
                body = root.find("w:body", _NS)
                if body is None:
                    return ExtractionResult(
                        success=False,
                        extractor_used=self.name,
                        error_message="Invalid DOCX: missing w:body",
                    )

                md_blocks: list[str] = []
                all_links: list[DocxHyperlink] = []
                sections: list[DocxSection] = []
                heading_stack: dict[int, str] = {}
                current_heading = path.stem
                current_level = 1
                current_lines: list[str] = []
                current_has_table = False
                table_count = 0
                paragraph_count = 0

                def _flush_section() -> None:
                    if not current_lines:
                        return
                    ordered_path = " > ".join(
                        heading_stack[lvl] for lvl in sorted(heading_stack) if heading_stack[lvl]
                    ) or current_heading
                    sections.append(
                        DocxSection(
                            section_index=len(sections),
                            heading_level=current_level,
                            heading_path=ordered_path,
                            title=current_heading,
                            markdown_body="\n\n".join(current_lines),
                            has_table=current_has_table,
                        )
                    )

                for child in body:
                    tag = child.tag.rsplit("}", 1)[-1]
                    if tag == "p":
                        txt, plinks = _extract_paragraph_text_and_links(
                            child, rels, current_heading
                        )
                        all_links.extend(plinks)
                        if not txt:
                            continue
                        paragraph_count += 1
                        h_level = _detect_heading_level(child)
                        if h_level > 0:
                            _flush_section()
                            heading_stack = {
                                k: v for k, v in heading_stack.items() if k < h_level
                            }
                            heading_stack[h_level] = txt
                            current_heading = txt
                            current_level = h_level
                            current_lines = []
                            current_has_table = False
                            md_blocks.append(f"{'#' * h_level} {txt}")
                        else:
                            current_lines.append(txt)
                            md_blocks.append(txt)
                    elif tag == "tbl":
                        tbl_md, tlinks = _render_table_markdown(
                            child, rels, current_heading
                        )
                        all_links.extend(tlinks)
                        if tbl_md:
                            table_count += 1
                            current_has_table = True
                            current_lines.append(tbl_md)
                            md_blocks.append(tbl_md)

                _flush_section()

                # Embedded media manifest (+ optional local cache extraction)
                media_names = sorted(n for n in names if n.startswith("word/media/"))
                media_manifest: list[dict[str, Any]] = []
                if media_names:
                    file_hash = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
                    for mname in media_names:
                        raw = zf.read(mname)
                        saved_path: str | None = None
                        if media_output_dir is not None:
                            out_dir = Path(media_output_dir) / file_hash
                            out_dir.mkdir(parents=True, exist_ok=True)
                            dest = out_dir / Path(mname).name
                            dest.write_bytes(raw)
                            saved_path = str(dest)
                        media_manifest.append(
                            {
                                "archive_path": mname,
                                "filename": Path(mname).name,
                                "size_bytes": len(raw),
                                "sha256": hashlib.sha256(raw).hexdigest()[:16],
                                "saved_path": saved_path,
                            }
                        )

                full_markdown = "\n\n".join(md_blocks)
                duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                return ExtractionResult(
                    success=True,
                    content_text=full_markdown,
                    extraction_confidence=0.98,
                    extractor_used=self.name,
                    extraction_duration_ms=duration_ms,
                    pages_extracted=max(1, len(sections)),
                    metadata={
                        "paragraph_count": paragraph_count,
                        "table_count": table_count,
                        "hyperlink_count": len(all_links),
                        "media_count": len(media_manifest),
                        "hyperlinks": [asdict(h) for h in all_links],
                        "sections": [asdict(s) for s in sections],
                        "media_manifest": media_manifest,
                    },
                )
        except (OSError, zipfile.BadZipFile, ET.ParseError, KeyError) as exc:
            return ExtractionResult(
                success=False,
                extractor_used=self.name,
                error_message=str(exc),
                extraction_duration_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )

    async def extract(self, file_path: Path) -> ExtractionResult:
        return self.extract_sync(file_path)


__all__ = [
    "DocxConverter",
    "DocxHyperlink",
    "DocxSection",
    "clean_google_docs_artifacts",
]
