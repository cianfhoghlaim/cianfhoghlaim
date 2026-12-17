"""Dual-layer separator for iPad-annotated born-digital academic and Leaving Cert PDFs.

Separates born-digital academic/exam PDFs annotated in GoodNotes, Notability,
Apple PencilKit, or iOS/iPadOS PDF Markup into two aligned layers:
- **Layer A (`printed_pages`)**: per-page born-digital printed text, detected
  language (`"ga"`, `"en"`, or `"bilingual"`), and parsed question identifiers
  (`Q1(a)`, `Ceist 1(a)`, etc.).
- **Layer B (`ink_layers`)**: per-page full-page raster PNG bytes, isolated
  student-ink PNG bytes (via `annots=True` vs `annots=False` pixel-diffing,
  blank-template diffing, or flattened freehand vector ink rendering), ink
  coverage ratio, and bounding boxes of handwritten/highlighted regions.
"""
from __future__ import annotations

import io
import re
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

from PIL import Image, ImageChops, ImageDraw

try:
    import pymupdf as fitz  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    import fitz  # type: ignore[import-not-found,no-redef]


_MARKUP_ANNOT_NAMES: frozenset[str] = frozenset(
    {
        "Ink",
        "FreeText",
        "Highlight",
        "Underline",
        "StrikeOut",
        "Squiggly",
        "Stamp",
        "Polygon",
        "PolyLine",
    }
)

_GAELIC_FADA_CHARS: frozenset[str] = frozenset("áéíóúÁÉÍÓÚ")

_IRISH_EXAM_WORDS: frozenset[str] = frozenset(
    {
        "ceist",
        "freagra",
        "freagair",
        "marc",
        "marcanna",
        "scrúdú",
        "scrudu",
        "ardleibhéal",
        "gnáthleibhéal",
        "páipéar",
        "cuid",
        "roinn",
        "ríomh",
        "mínigh",
        "taispeáin",
        "cothromóid",
        "léaráid",
        "foirmle",
        "agus",
        "tá",
        "bhí",
        "déan",
        "faigh",
        "tabhair",
    }
)

_ENGLISH_EXAM_WORDS: frozenset[str] = frozenset(
    {
        "question",
        "answer",
        "marks",
        "examination",
        "higher",
        "ordinary",
        "level",
        "paper",
        "section",
        "calculate",
        "explain",
        "show",
        "solve",
        "find",
        "hence",
        "prove",
        "diagram",
        "equation",
        "formula",
        "the",
        "with",
        "from",
    }
)

_QUESTION_ID_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "ceist",
        re.compile(
            r"\bCeist\s*(\d+)\s*(\([a-z]\)(?:\s*\([ivx]+\))?)?",
            re.IGNORECASE,
        ),
    ),
    (
        "q_explicit",
        re.compile(
            r"\bQ(?:uestion)?\.?\s*(\d+)\s*(\([a-z]\)(?:\s*\([ivx]+\))?)?",
            re.IGNORECASE,
        ),
    ),
    (
        "numbered_part",
        re.compile(
            r"(?:^|\n)\s*(\d{1,2})\.?\s*(\([a-z]\)(?:\s*\([ivx]+\))?)",
        ),
    ),
)

_WORD_TOKEN_RE = re.compile(r"[A-Za-zÁÉÍÓÚáéíóú]{2,}")


@dataclass(frozen=True)
class InkBoundingBox:
    """Pixel-space bounding box of a handwritten or highlighted student markup region."""

    x0: int
    y0: int
    x1: int
    y1: int
    kind: str = "ink"

    def __iter__(self) -> Iterator[int]:
        yield self.x0
        yield self.y0
        yield self.x1
        yield self.y1

    def to_dict(self) -> dict[str, Any]:
        return {
            "x0": self.x0,
            "y0": self.y0,
            "x1": self.x1,
            "y1": self.y1,
            "kind": self.kind,
        }


@dataclass(frozen=True)
class PrintedPageLayer:
    """Layer A: born-digital printed question stem layer for a single page."""

    page_number: int
    printed_text: str
    language: str
    question_ids: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PageInkLayer:
    """Layer B: student handwriting / highlight raster layer for a single page."""

    page_number: int
    full_page_png: bytes
    isolated_ink_png: bytes
    ink_coverage_ratio: float
    bounding_boxes: list[InkBoundingBox] = field(default_factory=list)
    annotation_types: list[str] = field(default_factory=list)
    has_ink: bool = False


@dataclass(frozen=True)
class AnnotatedPdfSeparation:
    """Complete dual-layer separation output for an iPad-annotated exam/academic PDF."""

    pdf_path: Path
    page_count: int
    has_annotations: bool
    dominant_language: str
    printed_pages: list[PrintedPageLayer]
    ink_layers: list[PageInkLayer]


def detect_page_language(text: str) -> str:
    """Classify printed exam text into `'ga'`, `'en'`, or `'bilingual'`."""
    if not text or not text.strip():
        return "en"

    tokens = [tok.lower() for tok in _WORD_TOKEN_RE.findall(text)]
    fada_count = sum(1 for ch in text if ch in _GAELIC_FADA_CHARS)
    ga_hits = sum(1 for tok in tokens if tok in _IRISH_EXAM_WORDS)
    en_hits = sum(1 for tok in tokens if tok in _ENGLISH_EXAM_WORDS)

    has_irish = fada_count >= 1 or ga_hits >= 1
    has_english = en_hits >= 1

    if has_irish and has_english:
        return "bilingual"
    if has_irish:
        return "ga"
    return "en"


def parse_question_ids(text: str) -> list[str]:
    """Extract canonical question IDs such as `Q1(a)` and `Ceist 1(a)` in appearance order."""
    if not text:
        return []

    found_with_pos: list[tuple[int, str]] = []
    for kind, pattern in _QUESTION_ID_PATTERNS:
        for match in pattern.finditer(text):
            q_num = match.group(1)
            part = re.sub(r"\s+", "", match.group(2) or "")
            if kind == "ceist":
                qid = f"Ceist {q_num}{part}"
            else:
                qid = f"Q{q_num}{part}"
            found_with_pos.append((match.start(), qid))

    found_with_pos.sort(key=lambda item: item[0])
    seen: set[str] = set()
    ordered: list[str] = []
    for _, qid in found_with_pos:
        if qid not in seen:
            seen.add(qid)
            ordered.append(qid)
    return ordered


def _extract_page_annot_types(page: Any) -> list[str]:
    """Return markup annotation type names (`/Ink`, `/FreeText`, `/Highlight`, `/Underline`, ...)."""
    detected: list[str] = []
    annots_fn = getattr(page, "annots", None)
    if not callable(annots_fn):
        return detected
    try:
        annots_iter = annots_fn()
        if annots_iter is None:
            return detected
        for annot in annots_iter:
            annot_type = getattr(annot, "type", None)
            type_name: str | None = None
            if isinstance(annot_type, (tuple, list)) and len(annot_type) >= 2:
                if isinstance(annot_type[1], str):
                    type_name = annot_type[1].lstrip("/")
            elif isinstance(annot_type, str):
                type_name = annot_type.lstrip("/")
            if type_name and type_name in _MARKUP_ANNOT_NAMES:
                detected.append(type_name)
    except Exception:  # noqa: BLE001
        return detected
    return detected


def _extract_freehand_drawings(page: Any) -> list[dict[str, Any]]:
    """Return vector drawing dicts that correspond to freehand Apple Pencil / stylus ink."""
    get_drawings = getattr(page, "get_drawings", None)
    if not callable(get_drawings):
        return []
    try:
        drawings = get_drawings()
        if not isinstance(drawings, list):
            return []
    except Exception:  # noqa: BLE001
        return []

    freehand: list[dict[str, Any]] = []
    curve_segments = 0
    diagonal_segments = 0
    stroke_paths = 0

    for d in drawings:
        if not isinstance(d, dict):
            continue
        items = d.get("items")
        if not isinstance(items, list) or not items:
            continue
        color = d.get("color")
        has_stroke = color is not None or d.get("type") in ("s", "fs")
        if not has_stroke:
            continue

        path_curves = 0
        path_diagonals = 0
        for item in items:
            if not isinstance(item, (tuple, list)) or not item:
                continue
            op = item[0]
            if op in ("c", "qu"):
                path_curves += 1
            elif op == "l" and len(item) >= 3:
                p1, p2 = item[1], item[2]
                x1 = float(getattr(p1, "x", p1[0] if isinstance(p1, (tuple, list)) else 0.0))
                y1 = float(getattr(p1, "y", p1[1] if isinstance(p1, (tuple, list)) else 0.0))
                x2 = float(getattr(p2, "x", p2[0] if isinstance(p2, (tuple, list)) else 0.0))
                y2 = float(getattr(p2, "y", p2[1] if isinstance(p2, (tuple, list)) else 0.0))
                if abs(x2 - x1) > 0.5 and abs(y2 - y1) > 0.5:
                    path_diagonals += 1

        if path_curves > 0 or path_diagonals > 0:
            freehand.append(d)
            curve_segments += path_curves
            diagonal_segments += path_diagonals
            stroke_paths += 1

    # Require enough non-rect / freehand geometry so ordinary table borders never false-trigger
    if (
        curve_segments >= 2
        or diagonal_segments >= 4
        or (stroke_paths >= 3 and (curve_segments + diagonal_segments) >= 3)
        or len(drawings) >= 30 and len(freehand) >= 3
    ):
        return freehand
    return []


def _has_full_page_raster_overlay_over_text(page: Any, text_len: int | None = None) -> bool:
    """Detect full-page raster image overlays superimposed over born-digital printed text."""
    if text_len is None:
        get_text = getattr(page, "get_text", None)
        if not callable(get_text):
            return False
        try:
            txt = get_text()
        except Exception:  # noqa: BLE001
            return False
        text_len = len(txt.strip()) if isinstance(txt, str) else 0

    if text_len < 15:
        return False

    page_rect = getattr(page, "rect", None)
    page_w = float(getattr(page_rect, "width", 0.0) or 0.0)
    page_h = float(getattr(page_rect, "height", 0.0) or 0.0)
    if page_w <= 0.0 or page_h <= 0.0:
        return False
    page_area = page_w * page_h

    get_images = getattr(page, "get_images", None)
    get_image_rects = getattr(page, "get_image_rects", None)
    if not callable(get_images) or not callable(get_image_rects):
        return False

    try:
        images = get_images(full=True)
    except TypeError:
        try:
            images = get_images()
        except Exception:  # noqa: BLE001
            return False
    except Exception:  # noqa: BLE001
        return False

    if not isinstance(images, list) or not images:
        return False

    for img_entry in images:
        if not isinstance(img_entry, (tuple, list)) or not img_entry:
            continue
        xref = img_entry[0]
        if not isinstance(xref, int):
            continue
        try:
            rects = get_image_rects(xref)
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(rects, list):
            continue
        for rect in rects:
            rw = float(getattr(rect, "width", 0.0) or 0.0)
            rh = float(getattr(rect, "height", 0.0) or 0.0)
            if rw > 0.0 and rh > 0.0 and (rw * rh) / page_area >= 0.45:
                return True
    return False


def page_has_handwritten_or_markup_annotations(
    page: Any,
    *,
    text_len: int | None = None,
) -> bool:
    """Inspect a single opened PyMuPDF page for PDF markup annotations, vector ink, or raster overlays."""
    if _extract_page_annot_types(page):
        return True
    if _extract_freehand_drawings(page):
        return True
    if _has_full_page_raster_overlay_over_text(page, text_len=text_len):
        return True
    return False


def doc_has_handwritten_or_markup_annotations(doc: Any) -> bool:
    """Inspect an already-opened PyMuPDF Document for iPad annotations or Apple Pencil strokes."""
    try:
        for page in doc:
            if page_has_handwritten_or_markup_annotations(page):
                return True
    except Exception:  # noqa: BLE001
        return False
    return False


def has_handwritten_or_markup_annotations(pdf_path: Path | str) -> bool:
    """Return True if `pdf_path` contains PDF ink/markup annotations, dense vector strokes, or raster overlays."""
    path = Path(pdf_path)
    if path.suffix.lower() != ".pdf" or not path.is_file():
        return False
    try:
        doc = fitz.open(str(path))
    except Exception:  # noqa: BLE001
        return False
    try:
        return doc_has_handwritten_or_markup_annotations(doc)
    finally:
        doc.close()


def _pixmap_to_pil_rgb(pix: Any) -> Image.Image:
    """Convert a PyMuPDF Pixmap to a 3-channel RGB Pillow Image."""
    if pix.alpha:
        rgba = Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)
        bg = Image.new("RGB", (pix.width, pix.height), (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        return bg
    if pix.n == 1:
        gray = Image.frombytes("L", (pix.width, pix.height), pix.samples)
        return gray.convert("RGB")
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def _pil_to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _compute_ink_layer_from_diff(
    img_with_ink: Image.Image,
    img_baseline: Image.Image,
    *,
    diff_threshold: int = 18,
    cell_size: int = 12,
) -> tuple[Image.Image, float, list[InkBoundingBox]]:
    """Isolate changed student ink pixels onto a clean white background + extract region bounding boxes."""
    if img_baseline.size != img_with_ink.size:
        img_baseline = img_baseline.resize(img_with_ink.size, Image.Resampling.BILINEAR)

    diff_rgb = ImageChops.difference(img_with_ink, img_baseline)
    diff_gray = diff_rgb.convert("L")
    mask = diff_gray.point(lambda p: 255 if p >= diff_threshold else 0)

    hist = mask.histogram()
    total_pixels = max(1, img_with_ink.width * img_with_ink.height)
    ink_pixels = int(hist[255]) if len(hist) > 255 else 0
    coverage = round(ink_pixels / total_pixels, 6)

    isolated = Image.new("RGB", img_with_ink.size, (255, 255, 255))
    if ink_pixels == 0:
        return isolated, 0.0, []

    isolated.paste(img_with_ink, mask=mask)
    bboxes = _connected_bboxes_from_mask(mask, cell_size=cell_size)
    return isolated, coverage, bboxes


def _connected_bboxes_from_mask(
    mask: Image.Image,
    *,
    cell_size: int = 12,
) -> list[InkBoundingBox]:
    """Group active ink pixels into connected-component bounding boxes via coarse grid clustering."""
    width, height = mask.size
    cols = max(1, (width + cell_size - 1) // cell_size)
    rows = max(1, (height + cell_size - 1) // cell_size)

    # Downsample with MAX (box dilation) by resizing or scanning crops
    active_cells: set[tuple[int, int]] = set()
    mask_bytes = mask.tobytes()
    for gy in range(rows):
        y_start = gy * cell_size
        y_end = min(height, y_start + cell_size)
        for gx in range(cols):
            x_start = gx * cell_size
            x_end = min(width, x_start + cell_size)
            found = False
            for y in range(y_start, y_end, 2):
                row_off = y * width
                if any(mask_bytes[row_off + x] > 0 for x in range(x_start, x_end, 2)):
                    found = True
                    break
            if not found:
                # Full check on remaining pixels if stride-2 missed a 1px stroke
                for y in range(y_start, y_end):
                    row_off = y * width
                    if any(mask_bytes[row_off + x] > 0 for x in range(x_start, x_end)):
                        found = True
                        break
            if found:
                active_cells.add((gx, gy))

    visited: set[tuple[int, int]] = set()
    bboxes: list[InkBoundingBox] = []

    for cell in sorted(active_cells, key=lambda c: (c[1], c[0])):
        if cell in visited:
            continue
        queue: deque[tuple[int, int]] = deque([cell])
        visited.add(cell)
        min_gx = max_gx = cell[0]
        min_gy = max_gy = cell[1]

        while queue:
            cx, cy = queue.popleft()
            min_gx = min(min_gx, cx)
            max_gx = max(max_gx, cx)
            min_gy = min(min_gy, cy)
            max_gy = max(max_gy, cy)
            for ny in range(cy - 1, cy + 2):
                for nx in range(cx - 1, cx + 2):
                    nb = (nx, ny)
                    if nb in active_cells and nb not in visited:
                        visited.add(nb)
                        queue.append(nb)

        x0 = max(0, min_gx * cell_size)
        y0 = max(0, min_gy * cell_size)
        x1 = min(width, (max_gx + 1) * cell_size)
        y1 = min(height, (max_gy + 1) * cell_size)
        sub_bbox = mask.crop((x0, y0, x1, y1)).getbbox()
        if sub_bbox is not None:
            sx0, sy0, sx1, sy1 = sub_bbox
            bboxes.append(
                InkBoundingBox(
                    x0=x0 + sx0,
                    y0=y0 + sy0,
                    x1=x0 + sx1,
                    y1=y0 + sy1,
                    kind="ink",
                )
            )

    return bboxes


def _render_flattened_drawings_ink_layer(
    page: Any,
    freehand_drawings: list[dict[str, Any]],
    *,
    width_px: int,
    height_px: int,
    scale: float,
) -> tuple[Image.Image, float, list[InkBoundingBox]]:
    """Reconstruct an isolated student-ink PNG directly from flattened vector pencil strokes."""
    canvas = Image.new("RGB", (width_px, height_px), (255, 255, 255))
    mask = Image.new("L", (width_px, height_px), 0)
    draw_rgb = ImageDraw.Draw(canvas)
    draw_mask = ImageDraw.Draw(mask)

    for d in freehand_drawings:
        raw_color = d.get("color") or (0.05, 0.2, 0.7)
        if isinstance(raw_color, (tuple, list)) and len(raw_color) >= 3:
            rgb = tuple(max(0, min(255, int(round(float(c) * 255)))) for c in raw_color[:3])
        else:
            rgb = (20, 60, 180)
        stroke_w = max(2, int(round(float(d.get("width") or 1.5) * scale)))

        for item in d.get("items", []):
            if not isinstance(item, (tuple, list)) or not item:
                continue
            op = item[0]
            if op == "l" and len(item) >= 3:
                p1, p2 = item[1], item[2]
                pts = [
                    (float(p1.x) * scale, float(p1.y) * scale),
                    (float(p2.x) * scale, float(p2.y) * scale),
                ]
                draw_rgb.line(pts, fill=rgb, width=stroke_w)
                draw_mask.line(pts, fill=255, width=stroke_w)
            elif op == "c" and len(item) >= 5:
                p1, p2, p3, p4 = item[1], item[2], item[3], item[4]
                pts = []
                for step in range(9):
                    t = step / 8.0
                    mt = 1.0 - t
                    bx = (
                        (mt**3) * float(p1.x)
                        + 3 * (mt**2) * t * float(p2.x)
                        + 3 * mt * (t**2) * float(p3.x)
                        + (t**3) * float(p4.x)
                    ) * scale
                    by = (
                        (mt**3) * float(p1.y)
                        + 3 * (mt**2) * t * float(p2.y)
                        + 3 * mt * (t**2) * float(p3.y)
                        + (t**3) * float(p4.y)
                    ) * scale
                    pts.append((bx, by))
                draw_rgb.line(pts, fill=rgb, width=stroke_w)
                draw_mask.line(pts, fill=255, width=stroke_w)

    hist = mask.histogram()
    ink_pixels = int(hist[255]) if len(hist) > 255 else 0
    total_pixels = max(1, width_px * height_px)
    coverage = round(ink_pixels / total_pixels, 6)
    bboxes = _connected_bboxes_from_mask(mask) if ink_pixels > 0 else []
    return canvas, coverage, bboxes


def separate_annotated_pdf_layers(
    pdf_path: Path | str,
    blank_template_path: Path | str | None = None,
    dpi: int = 180,
) -> AnnotatedPdfSeparation:
    """Separate an iPad-annotated academic/exam PDF into printed Layer A and student-ink Layer B."""
    source_path = Path(pdf_path)
    if not source_path.is_file():
        raise FileNotFoundError(f"Annotated PDF not found: {source_path}")

    template_doc = None
    if blank_template_path is not None and Path(blank_template_path).is_file():
        template_doc = fitz.open(str(blank_template_path))

    doc = fitz.open(str(source_path))
    printed_pages: list[PrintedPageLayer] = []
    ink_layers: list[PageInkLayer] = []
    scale = dpi / 72.0

    try:
        for idx, page in enumerate(doc):
            page_num = idx + 1
            raw_text = page.get_text("text") or ""
            if not raw_text.strip() and template_doc is not None and idx < len(template_doc):
                raw_text = template_doc[idx].get_text("text") or ""

            lang = detect_page_language(raw_text)
            q_ids = parse_question_ids(raw_text)
            printed_pages.append(
                PrintedPageLayer(
                    page_number=page_num,
                    printed_text=raw_text,
                    language=lang,
                    question_ids=q_ids,
                )
            )

            annot_types = _extract_page_annot_types(page)
            pix_full = page.get_pixmap(dpi=dpi, annots=True)
            img_full = _pixmap_to_pil_rgb(pix_full)

            if template_doc is not None and idx < len(template_doc):
                pix_base = template_doc[idx].get_pixmap(dpi=dpi, annots=False)
                img_base = _pixmap_to_pil_rgb(pix_base)
            else:
                pix_base = page.get_pixmap(dpi=dpi, annots=False)
                img_base = _pixmap_to_pil_rgb(pix_base)

            isolated_img, coverage, bboxes = _compute_ink_layer_from_diff(img_full, img_base)

            # Fallback when Apple Pencil strokes were flattened directly into page vector streams
            # without a separate blank_template_path:
            if coverage == 0.0 and template_doc is None:
                freehand = _extract_freehand_drawings(page)
                if freehand:
                    isolated_img, coverage, bboxes = _render_flattened_drawings_ink_layer(
                        page,
                        freehand,
                        width_px=img_full.width,
                        height_px=img_full.height,
                        scale=scale,
                    )
                    if "FlattenedVectorInk" not in annot_types:
                        annot_types = [*annot_types, "FlattenedVectorInk"]

            # Also merge explicit PDF annotation bounding boxes when present
            if not bboxes and annot_types:
                try:
                    for annot in page.annots() or []:
                        r = annot.rect
                        bboxes.append(
                            InkBoundingBox(
                                x0=max(0, int(r.x0 * scale)),
                                y0=max(0, int(r.y0 * scale)),
                                x1=min(img_full.width, int(r.x1 * scale)),
                                y1=min(img_full.height, int(r.y1 * scale)),
                                kind="annot",
                            )
                        )
                except Exception:  # noqa: BLE001
                    pass

            ink_layers.append(
                PageInkLayer(
                    page_number=page_num,
                    full_page_png=_pil_to_png_bytes(img_full),
                    isolated_ink_png=_pil_to_png_bytes(isolated_img),
                    ink_coverage_ratio=coverage,
                    bounding_boxes=bboxes,
                    annotation_types=annot_types,
                    has_ink=bool(coverage > 0.0 or bboxes or annot_types),
                )
            )
    finally:
        doc.close()
        if template_doc is not None:
            template_doc.close()

    langs = {p.language for p in printed_pages if p.printed_text.strip()}
    if "bilingual" in langs or ("ga" in langs and "en" in langs):
        dominant_lang = "bilingual"
    elif "ga" in langs:
        dominant_lang = "ga"
    else:
        dominant_lang = "en"

    any_annots = any(layer.has_ink for layer in ink_layers)
    return AnnotatedPdfSeparation(
        pdf_path=source_path,
        page_count=len(printed_pages),
        has_annotations=any_annots,
        dominant_language=dominant_lang,
        printed_pages=printed_pages,
        ink_layers=ink_layers,
    )


@dataclass(frozen=True)
class QuestionAnchorSpan:
    """Printed Layer-A question stem anchor with normalized vertical span on a page."""

    question_id: str
    y0_norm: float
    y1_norm: float
    printed_stem: str
    language: str


def extract_page_question_anchors(page: Any) -> list[QuestionAnchorSpan]:
    """Extract ordered `QuestionAnchorSpan` blocks (`Ceist 1(a)` / `Q1(a)`) with normalized Y ranges."""
    page_rect = getattr(page, "rect", None)
    page_h = max(float(getattr(page_rect, "height", 842.0) or 842.0), 1.0)
    try:
        blocks = page.get_text("blocks") or []
    except Exception:  # noqa: BLE001
        return []

    anchors: list[QuestionAnchorSpan] = []
    for blk in sorted(blocks, key=lambda b: (float(b[1]), float(b[0]))):
        if len(blk) < 5:
            continue
        txt = str(blk[4] or "").strip()
        if not txt:
            continue
        q_ids = parse_question_ids(txt)
        if not q_ids:
            continue
        y0 = max(0.0, min(1.0, float(blk[1]) / page_h))
        y1 = max(0.0, min(1.0, float(blk[3]) / page_h))
        anchors.append(
            QuestionAnchorSpan(
                question_id=q_ids[0],
                y0_norm=round(y0, 4),
                y1_norm=round(y1, 4),
                printed_stem=txt[:600],
                language=detect_page_language(txt),
            )
        )
    return anchors


def crop_ink_regions_for_htr(
    ink_layer: PageInkLayer,
    printed_layer: PrintedPageLayer,
    out_dir: Path,
    *,
    anchors: list[QuestionAnchorSpan] | None = None,
    padding_px: int = 12,
) -> list[dict[str, Any]]:
    """Save per-region isolated-ink & full-context PNG crops mapped to their enclosing `Ceist`/`Q` anchor."""
    if not ink_layer.has_ink or not ink_layer.bounding_boxes:
        return []

    out_dir.mkdir(parents=True, exist_ok=True)
    full_img = Image.open(io.BytesIO(ink_layer.full_page_png)).convert("RGB")
    ink_img = Image.open(io.BytesIO(ink_layer.isolated_ink_png)).convert("RGB")
    w_px, h_px = full_img.size
    eff_anchors = anchors or []

    crops: list[dict[str, Any]] = []
    for idx, box in enumerate(ink_layer.bounding_boxes):
        x0 = max(0, box.x0 - padding_px)
        y0 = max(0, box.y0 - padding_px)
        x1 = min(w_px, box.x1 + padding_px)
        y1 = min(h_px, box.y1 + padding_px)
        if x1 - x0 < 8 or y1 - y0 < 8:
            continue

        y_mid_norm = ((y0 + y1) * 0.5) / max(1, h_px)
        matched_anchor: QuestionAnchorSpan | None = None
        for anc in eff_anchors:
            if anc.y0_norm <= y_mid_norm + 0.05:
                matched_anchor = anc
        if matched_anchor is None and eff_anchors:
            matched_anchor = eff_anchors[0]

        qid = (
            matched_anchor.question_id
            if matched_anchor is not None
            else (
                printed_layer.question_ids[0]
                if printed_layer.question_ids
                else ("Ceist 1(a)" if printed_layer.language == "ga" else "Q1(a)")
            )
        )
        stem = matched_anchor.printed_stem if matched_anchor is not None else printed_layer.printed_text[:600]

        ink_crop_path = out_dir / f"p{ink_layer.page_number:02d}_r{idx:02d}_ink.png"
        full_crop_path = out_dir / f"p{ink_layer.page_number:02d}_r{idx:02d}_full.png"
        ink_img.crop((x0, y0, x1, y1)).save(ink_crop_path, format="PNG")
        full_img.crop((x0, y0, x1, y1)).save(full_crop_path, format="PNG")

        crops.append(
            {
                "region_index": idx,
                "page_number": ink_layer.page_number,
                "question_id": qid,
                "printed_question_stem": stem,
                "bbox_norm": [
                    round(x0 / max(1, w_px), 5),
                    round(y0 / max(1, h_px), 5),
                    round(x1 / max(1, w_px), 5),
                    round(y1 / max(1, h_px), 5),
                ],
                "isolated_ink_crop_path": str(ink_crop_path),
                "full_context_crop_path": str(full_crop_path),
            }
        )
    return crops


__all__ = [
    "AnnotatedPdfSeparation",
    "InkBoundingBox",
    "PageInkLayer",
    "PrintedPageLayer",
    "QuestionAnchorSpan",
    "crop_ink_regions_for_htr",
    "detect_page_language",
    "doc_has_handwritten_or_markup_annotations",
    "extract_page_question_anchors",
    "has_handwritten_or_markup_annotations",
    "page_has_handwritten_or_markup_annotations",
    "parse_question_ids",
    "separate_annotated_pdf_layers",
]
