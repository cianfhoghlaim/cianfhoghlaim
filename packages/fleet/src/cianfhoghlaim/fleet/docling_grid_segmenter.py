"""cianfhoghlaim.fleet.docling_grid_segmenter — row × column curriculum grid detection.

Promoted into `packages/fleet` with zero cross-`sruth` imports so UK NCCE
learning graphs, NCCA specification tables, and WJEC/SQA/CCEA assessment grids
share one pure-Python + optional-Docling row × column grid detector.
"""
from __future__ import annotations

import io
import logging
import re
from collections.abc import Iterable
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GridCell:
    """One cell in a detected row × column learning grid."""

    row_label: str
    column_label: str
    text: str


@dataclass(frozen=True)
class DetectedGrid:
    """A row × column grid extracted from a syllabus or learning-graph PDF page."""

    row_labels: tuple[str, ...]
    column_labels: tuple[str, ...]
    cells: tuple[GridCell, ...]
    confidence: float

    def is_valid(self) -> bool:
        return len(self.row_labels) >= 2 and len(self.column_labels) >= 2

    def to_markdown(self) -> str:
        if not self.is_valid():
            return ""
        header = "| (row) | " + " | ".join(self.column_labels) + " |"
        sep = "| --- | " + " | ".join(["---"] * len(self.column_labels)) + " |"
        idx: dict[tuple[str, str], str] = {
            (c.row_label, c.column_label): c.text for c in self.cells
        }
        body_rows = [
            "| "
            + row_label
            + " | "
            + " | ".join(idx.get((row_label, col), "") for col in self.column_labels)
            + " |"
            for row_label in self.row_labels
        ]
        return "\n".join([header, sep, *body_rows])


_LESSON_HEADER_RE = re.compile(
    r"^(lesson|les|column|col|y[0-9]+|term|unit|step|wk|week|strand|alt)"
    r"[\s\-\.]*(\d+|[ivx]+)$",
    flags=re.IGNORECASE,
)

_ROW_HEADER_HINTS = (
    "variable",
    "selection",
    "iteration",
    "function",
    "loop",
    "condition",
    "operator",
    "sequence",
    "decomposition",
    "abstraction",
    "evaluation",
    "algorithm",
    "pattern",
    "data",
    "input",
    "output",
    "testing",
    "modelling",
)


def _is_header_line(p: str) -> bool:
    parts = [c.strip() for c in p.split("|") if c.strip()]
    return len(parts) >= 2


def detect_grid(paragraphs: Iterable[str]) -> DetectedGrid | None:
    """Heuristically detect a row × column grid from extracted PDF paragraphs."""
    para_list = [p.strip() for p in paragraphs if p and p.strip()]
    if len(para_list) < 4:
        return None

    column_labels: list[str] = []
    column_idx = -1
    for i, p in enumerate(para_list[:4]):
        if "|" in p and _is_header_line(p):
            parts = [cell.strip() for cell in p.split("|") if cell.strip()]
            if len(parts) >= 2 and all(_LESSON_HEADER_RE.match(part) for part in parts):
                column_labels = parts
                column_idx = i
                break

    if not column_labels or column_idx < 0:
        return None

    row_labels: list[str] = []
    row_idx_start = column_idx + 1
    for p in para_list[row_idx_start : row_idx_start + 12]:
        words = p.split()
        if 1 <= len(words) <= 3 and any(hint in p.lower() for hint in _ROW_HEADER_HINTS):
            row_labels.append(p)
        else:
            break
    if len(row_labels) < 2:
        return None

    cell_start = row_idx_start + len(row_labels)
    cell_paras = para_list[cell_start:]
    cells: list[GridCell] = []
    n_cols = len(column_labels)
    for ri, row_label in enumerate(row_labels):
        for ci, col_label in enumerate(column_labels):
            idx = ri * n_cols + ci
            text = cell_paras[idx] if idx < len(cell_paras) else ""
            cells.append(GridCell(row_label=row_label, column_label=col_label, text=text))

    return DetectedGrid(
        row_labels=tuple(row_labels),
        column_labels=tuple(column_labels),
        cells=tuple(cells),
        confidence=0.65,
    )


def _docling_extract_paragraphs(content: bytes) -> tuple[list[str], bool]:
    try:
        from docling.datamodel.base_models import DocumentStream  # type: ignore[import-not-found]
        from docling.document_converter import DocumentConverter  # type: ignore[import-not-found]
    except ImportError:
        return [], False

    try:
        converter = DocumentConverter()
        doc = converter.convert(DocumentStream(name="in.pdf", stream=io.BytesIO(content)))
        markdown = doc.document.export_to_markdown()
        paragraphs = [p.strip() for p in re.split(r"\n{2,}", markdown) if p and p.strip()]
        return paragraphs, True
    except Exception as exc:
        logger.warning("docling_grid_segmenter: Docling convert failed: %s", exc)
        return [], True


def _pypdf_fallback_markdown(content: bytes) -> str:
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(content))
        pages = [(p.extract_text() or "").strip() for p in reader.pages]
        return "\n\n".join(p for p in pages if p)
    except Exception:
        pass

    try:
        import pypdfium2 as pdfium  # type: ignore[import-not-found]

        doc = pdfium.PdfDocument(content)
        pages = [(doc[i].get_textpage().get_text_range() or "").strip() for i in range(len(doc))]
        return "\n\n".join(p for p in pages if p)
    except Exception as exc:
        logger.warning("docling_grid_segmenter: PDF fallback failed: %s", exc)
        return ""


def extract_markdown_with_grid(
    content: bytes,
    *,
    fallback_to_pypdf: bool = True,
) -> str:
    """Convert PDF bytes to Markdown, preserving row × column grid tables when detected."""
    paragraphs, docling_available = _docling_extract_paragraphs(content)
    if docling_available and paragraphs:
        grid = detect_grid(paragraphs)
        if grid is not None and grid.is_valid():
            return grid.to_markdown()

    if not fallback_to_pypdf:
        return "\n\n".join(paragraphs)

    raw_text = _pypdf_fallback_markdown(content)
    if raw_text:
        fallback_paras = [p.strip() for p in re.split(r"\n{2,}", raw_text) if p.strip()]
        grid = detect_grid(fallback_paras)
        if grid is not None and grid.is_valid():
            return grid.to_markdown()
        return raw_text
    return "\n\n".join(paragraphs)


__all__ = [
    "DetectedGrid",
    "GridCell",
    "detect_grid",
    "extract_markdown_with_grid",
]
