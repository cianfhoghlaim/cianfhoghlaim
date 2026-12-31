"""Pure PyMuPDF (fitz) + optional read-only Zotero SQLite highlight & annotation extractor.

Extracts reader highlights, underlines, squiggly/strikeout markups, sticky notes, and
free-text annotations from academic PDFs in `leabharlann/zotero/` (strictly read-only)
and optionally merges internal Zotero 6/7 annotations from a read-only `zotero.sqlite`
(`file:{path}?mode=ro&immutable=1`).

All lineage runs are recorded via `observability.run_lineage.RunLineageRecorder` into
local `stedding/` DuckDB/DuckLake — NEVER writing inside `/Users/.../dev/leabharlann`.
"""

from __future__ import annotations

import colorsys
import csv
import hashlib
import json
import sqlite3
import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import structlog

try:
    import pymupdf as fitz
except ImportError:  # pragma: no cover
    import fitz  # type: ignore[no-redef]

from observability.run_lineage import RunLineageRecorder

logger = structlog.get_logger(__name__)

# Supported PyMuPDF PDF annotation type codes:
#   0 = /Text (sticky note)
#   2 = /FreeText
#   7 = /Polygon
#   8 = /Highlight
#   9 = /Underline
#  10 = /Squiggly
#  11 = /StrikeOut
#  13 = /Stamp
#  15 = /Ink (iPad / Apple Pencil handwritten margin notes)
SUPPORTED_PDF_ANNOT_TYPES: dict[int, str] = {
    0: "Text",
    2: "FreeText",
    7: "Polygon",
    8: "Highlight",
    9: "Underline",
    10: "Squiggly",
    11: "StrikeOut",
    13: "Stamp",
    15: "Ink",
}

# Zotero 6/7 internal `itemAnnotations.type` integer / string codes mapped to (name, fitz_code).
_ZOTERO_SQLITE_TYPE_MAP: dict[int | str, tuple[str, int]] = {
    1: ("Highlight", 8),
    2: ("Text", 0),
    3: ("Highlight", 8),
    4: ("Highlight", 8),
    5: ("Underline", 9),
    6: ("FreeText", 2),
    7: ("Ink", 15),
    "highlight": ("Highlight", 8),
    "note": ("Text", 0),
    "underline": ("Underline", 9),
    "freetext": ("FreeText", 2),
    "text": ("Text", 0),
    "strikeout": ("StrikeOut", 11),
    "squiggly": ("Squiggly", 10),
    "ink": ("Ink", 15),
}

CONTEXT_WINDOW_CHARS: int = 220


@dataclass(frozen=True)
class ZoteroManifestEntry:
    """One row from `leabharlann/zotero/MANIFEST.tsv`."""

    source: str
    storage_key: str
    src_path: str
    original_zotero_name: str
    flat_name: str
    sha256: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(frozen=True)
class ExtractedPdfAnnotation:
    """Normalized PDF or Zotero SQLite annotation with reconstructed span & semantic tag."""

    annotation_id: str
    pdf_path: str
    file_name: str
    storage_key: str
    paper_sha256: str
    page_number: int
    annotation_type: str
    annotation_type_code: int
    highlighted_text: str
    surrounding_context: str
    color_hex: str
    semantic_tag: str
    bbox: list[float]
    author_comment: str
    author: str = ""
    extraction_source: str = "pdf_annot"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_sha256(pdf_path: Path, chunk_size: int = 65536) -> str:
    """Compute SHA-256 hex digest of a file strictly read-only."""
    digest = hashlib.sha256()
    with pdf_path.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def compute_annotation_id(
    paper_sha256: str,
    page_number: int,
    bbox: Sequence[float],
    text: str,
) -> str:
    """Deterministic SHA-256 ID over `paper_sha256:page:bbox:text`."""
    coords = list(bbox)[:4]
    while len(coords) < 4:
        coords.append(0.0)
    bbox_str = f"[{coords[0]:.4f},{coords[1]:.4f},{coords[2]:.4f},{coords[3]:.4f}]"
    payload = f"{paper_sha256}:{page_number}:{bbox_str}:{text.strip()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def rgb_to_hex(rgb: Sequence[float] | None) -> str:
    """Convert PyMuPDF `[r, g, b]` floats in `[0.0, 1.0]` to lowercase `#rrggbb`."""
    if not rgb or len(rgb) < 3:
        return ""
    r = max(0, min(255, round(float(rgb[0]) * 255.0)))
    g = max(0, min(255, round(float(rgb[1]) * 255.0)))
    b = max(0, min(255, round(float(rgb[2]) * 255.0)))
    return f"#{r:02x}{g:02x}{b:02x}"


def normalize_hex_color(raw_color: str | None) -> str:
    """Normalize a hex colour string such as `#FFD400` or `ffd400` to `#ffd400`."""
    if not raw_color:
        return ""
    cleaned = raw_color.strip().lower()
    if cleaned.startswith("#"):
        cleaned = cleaned[1:]
    if len(cleaned) == 3 and all(c in "0123456789abcdef" for c in cleaned):
        cleaned = "".join(c * 2 for c in cleaned)
    if len(cleaned) == 6 and all(c in "0123456789abcdef" for c in cleaned):
        return f"#{cleaned}"
    return ""


def classify_highlight_color(color_hex: str) -> str:
    """Map `#rrggbb` highlight colour to canonical semantic tag.

    Mapping:
      - yellow -> `core_claim`
      - red    -> `critique`
      - green  -> `methodology`
      - blue   -> `evidence_metric`
      - purple -> `definition`
      - other  -> `highlight`
    """
    norm = normalize_hex_color(color_hex)
    if not norm:
        return "highlight"
    r = int(norm[1:3], 16) / 255.0
    g = int(norm[3:5], 16) / 255.0
    b = int(norm[5:7], 16) / 255.0
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s < 0.15 or v < 0.12:
        return "highlight"
    deg = h * 360.0
    if deg < 25.0 or deg >= 335.0:
        return "critique"
    if 35.0 <= deg <= 75.0:
        return "core_claim"
    if 75.0 < deg <= 165.0:
        return "methodology"
    if 165.0 < deg <= 245.0:
        return "evidence_metric"
    if 245.0 < deg < 335.0:
        return "definition"
    return "highlight"


def load_zotero_manifest(manifest_tsv: Path) -> dict[str, ZoteroManifestEntry]:
    """Parse `leabharlann/zotero/MANIFEST.tsv` into a mapping keyed by `flat_name`.

    Columns: `source`, `storage_key`, `src_path`, `original_zotero_name`, `flat_name`, `sha256`.
    When duplicate `flat_name` rows exist (e.g. a secondary archive copy with `storage_key == "-"`),
    entries carrying a concrete Zotero 8-char `storage_key` take precedence.
    """
    manifest_path = Path(manifest_tsv)
    if not manifest_path.is_file():
        logger.debug("zotero_manifest_missing", path=str(manifest_path))
        return {}

    entries: dict[str, ZoteroManifestEntry] = {}
    with manifest_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            if not row:
                continue
            flat_name = (row.get("flat_name") or "").strip()
            if not flat_name:
                continue
            raw_key = (row.get("storage_key") or "").strip()
            storage_key = "" if raw_key == "-" else raw_key
            entry = ZoteroManifestEntry(
                source=(row.get("source") or "").strip(),
                storage_key=storage_key,
                src_path=(row.get("src_path") or "").strip(),
                original_zotero_name=(row.get("original_zotero_name") or flat_name).strip(),
                flat_name=flat_name,
                sha256=(row.get("sha256") or "").strip(),
            )
            existing = entries.get(flat_name)
            if existing is None or (not existing.storage_key and entry.storage_key):
                entries[flat_name] = entry
    return entries


def _build_page_word_index(
    words: list[tuple[Any, ...]],
) -> tuple[str, list[tuple[int, int]]]:
    """Join sorted words into normalized page text and record `(char_start, char_end)` per word."""
    offsets: list[tuple[int, int]] = []
    parts: list[str] = []
    cursor = 0
    for idx, w in enumerate(words):
        token = str(w[4])
        if idx > 0:
            parts.append(" ")
            cursor += 1
        start = cursor
        parts.append(token)
        cursor += len(token)
        offsets.append((start, cursor))
    return "".join(parts), offsets


def _quad_rects_for_annot(annot: Any) -> list[Any]:
    """Convert `annot.vertices` quadpoints into `fitz.Rect` boxes, falling back to `annot.rect`."""
    verts = getattr(annot, "vertices", None)
    rects: list[Any] = []
    if verts and len(verts) >= 4:
        for idx in range(0, len(verts) - 3, 4):
            try:
                quad = fitz.Quad(verts[idx : idx + 4])
                qrect = quad.rect
                if not qrect.is_empty:
                    rects.append(qrect)
            except Exception:
                continue
    if not rects:
        rects.append(annot.rect)
    return rects


def _word_matches_any_quad(word_tuple: tuple[Any, ...], quad_rects: Sequence[Any]) -> bool:
    """Return True if a PyMuPDF word box significantly overlaps any annotation quad rect."""
    wx0, wy0, wx1, wy1 = (
        float(word_tuple[0]),
        float(word_tuple[1]),
        float(word_tuple[2]),
        float(word_tuple[3]),
    )
    wrect = fitz.Rect(wx0, wy0, wx1, wy1)
    word_area = max(wrect.width * wrect.height, 1e-6)
    cx = (wx0 + wx1) * 0.5
    cy = (wy0 + wy1) * 0.5

    for qrect in quad_rects:
        if qrect.contains(fitz.Point(cx, cy)):
            return True
        inter = wrect & qrect
        if not inter.is_empty:
            overlap = (inter.width * inter.height) / word_area
            if overlap >= 0.30:
                return True
    return False


def _nearest_word_index(words: Sequence[tuple[Any, ...]], target_rect: Any) -> int | None:
    """Find the word index closest to `target_rect`'s midpoint (used for sticky notes)."""
    if not words:
        return None
    tx = (float(target_rect.x0) + float(target_rect.x1)) * 0.5
    ty = (float(target_rect.y0) + float(target_rect.y1)) * 0.5
    best_idx = 0
    best_dist = float("inf")
    for idx, w in enumerate(words):
        wx = (float(w[0]) + float(w[2])) * 0.5
        wy = (float(w[1]) + float(w[3])) * 0.5
        dist = (wx - tx) ** 2 + (wy - ty) ** 2
        if dist < best_dist:
            best_dist = dist
            best_idx = idx
    return best_idx


def _extract_annotations_from_doc(
    doc: Any,
    *,
    pdf_path_str: str,
    file_name: str,
    storage_key: str,
    paper_sha256: str,
) -> list[ExtractedPdfAnnotation]:
    """Shared read-only PyMuPDF document walker for path- and stream-opened PDFs."""
    results: list[ExtractedPdfAnnotation] = []
    seen_ids: set[str] = set()

    for page_idx, page in enumerate(doc):
        annots_iter = page.annots()
        if annots_iter is None:
            continue
        annots = list(annots_iter)
        if not annots:
            continue

        page_number = page_idx + 1
        page_rect = page.rect
        page_w = max(float(page_rect.width), 1.0)
        page_h = max(float(page_rect.height), 1.0)

        raw_words = page.get_text("words") or []
        words = sorted(raw_words, key=lambda w: (int(w[5]), int(w[6]), int(w[7])))
        page_text, word_offsets = _build_page_word_index(words)

        for annot in annots:
            annot_type_tuple = getattr(annot, "type", None) or (-1, "Unknown")
            type_code = int(annot_type_tuple[0])
            if type_code not in SUPPORTED_PDF_ANNOT_TYPES:
                continue
            type_name = SUPPORTED_PDF_ANNOT_TYPES[type_code]

            info = getattr(annot, "info", None) or {}
            author_comment = str(info.get("content") or "").strip()
            author = str(info.get("title") or "").strip()

            colors = getattr(annot, "colors", None) or {}
            rgb = colors.get("stroke") or colors.get("fill") or []
            color_hex = rgb_to_hex(rgb)
            semantic_tag = classify_highlight_color(color_hex)

            arect = annot.rect
            bbox = [
                round(max(0.0, min(1.0, (float(arect.x0) - float(page_rect.x0)) / page_w)), 6),
                round(max(0.0, min(1.0, (float(arect.y0) - float(page_rect.y0)) / page_h)), 6),
                round(max(0.0, min(1.0, (float(arect.x1) - float(page_rect.x0)) / page_w)), 6),
                round(max(0.0, min(1.0, (float(arect.y1) - float(page_rect.y0)) / page_h)), 6),
            ]

            matched_indices: list[int] = []
            if type_code in (8, 9, 10, 11):
                quad_rects = _quad_rects_for_annot(annot)
                matched_indices = [
                    idx for idx, w in enumerate(words) if _word_matches_any_quad(w, quad_rects)
                ]
                if not matched_indices:
                    matched_indices = [
                        idx for idx, w in enumerate(words) if _word_matches_any_quad(w, [arect])
                    ]

            if matched_indices:
                highlighted_text = " ".join(str(words[idx][4]) for idx in matched_indices).strip()
                span_start = word_offsets[matched_indices[0]][0]
                span_end = word_offsets[matched_indices[-1]][1]
                ctx_start = max(0, span_start - CONTEXT_WINDOW_CHARS)
                ctx_end = min(len(page_text), span_end + CONTEXT_WINDOW_CHARS)
                surrounding_context = page_text[ctx_start:ctx_end].strip()
            else:
                if type_code == 2:
                    # /FreeText carries its text directly in content or textbox
                    highlighted_text = author_comment or (page.get_textbox(arect) or "").strip()
                elif type_code in (8, 9, 10, 11):
                    highlighted_text = (page.get_textbox(arect) or "").strip()
                else:
                    # /Text sticky note icon: text lives in `author_comment`
                    highlighted_text = ""

                nearest_idx = _nearest_word_index(words, arect)
                if nearest_idx is not None and word_offsets:
                    anchor_start, anchor_end = word_offsets[nearest_idx]
                    ctx_start = max(0, anchor_start - CONTEXT_WINDOW_CHARS)
                    ctx_end = min(len(page_text), anchor_end + CONTEXT_WINDOW_CHARS)
                    surrounding_context = page_text[ctx_start:ctx_end].strip()
                else:
                    surrounding_context = page_text[: CONTEXT_WINDOW_CHARS * 2].strip()

            id_text = highlighted_text or author_comment
            annotation_id = compute_annotation_id(paper_sha256, page_number, bbox, id_text)
            if annotation_id in seen_ids:
                continue
            seen_ids.add(annotation_id)

            results.append(
                ExtractedPdfAnnotation(
                    annotation_id=annotation_id,
                    pdf_path=pdf_path_str,
                    file_name=file_name,
                    storage_key=storage_key,
                    paper_sha256=paper_sha256,
                    page_number=page_number,
                    annotation_type=type_name,
                    annotation_type_code=type_code,
                    highlighted_text=highlighted_text,
                    surrounding_context=surrounding_context,
                    color_hex=color_hex,
                    semantic_tag=semantic_tag,
                    bbox=bbox,
                    author_comment=author_comment,
                    author=author,
                    extraction_source="pdf_annot",
                )
            )
    return results


def extract_pdf_annotations(
    pdf_path: Path,
    storage_key: str = "",
    paper_sha256: str = "",
) -> list[ExtractedPdfAnnotation]:
    """Extract PDF markup & note annotations from `pdf_path` strictly read-only via PyMuPDF."""
    path = Path(pdf_path)
    if not path.is_file() or path.stat().st_size == 0:
        return []

    resolved_sha = paper_sha256 or compute_sha256(path)
    try:
        with fitz.open(str(path)) as doc:
            return _extract_annotations_from_doc(
                doc,
                pdf_path_str=str(path),
                file_name=path.name,
                storage_key=storage_key,
                paper_sha256=resolved_sha,
            )
    except Exception as exc:
        logger.warning("pdf_annotation_extract_failed", path=str(path), error=str(exc))
        return []


def extract_pdf_annotations_from_bytes(
    raw_bytes: bytes,
    *,
    pdf_path: str = "<memory>",
    storage_key: str = "",
    paper_sha256: str = "",
) -> list[ExtractedPdfAnnotation]:
    """Extract PDF markup & note annotations directly from in-memory PDF bytes."""
    if not raw_bytes:
        return []
    resolved_sha = paper_sha256 or hashlib.sha256(raw_bytes).hexdigest()
    file_name = Path(pdf_path).name if pdf_path else "<memory>.pdf"
    try:
        with fitz.open(stream=raw_bytes, filetype="pdf") as doc:
            return _extract_annotations_from_doc(
                doc,
                pdf_path_str=pdf_path,
                file_name=file_name,
                storage_key=storage_key,
                paper_sha256=resolved_sha,
            )
    except Exception as exc:
        logger.warning("pdf_bytes_annotation_extract_failed", path=pdf_path, error=str(exc))
        return []


def _parse_zotero_position(
    position_json: str,
    sort_index: str,
    page_label: str,
) -> tuple[int, list[float]]:
    """Extract 1-based `page_number` and normalized `[x0, y0, x1, y1]` bbox from Zotero SQLite fields."""
    page_number: int | None = None
    bbox = [0.0, 0.0, 0.0, 0.0]

    if position_json:
        try:
            pos = json.loads(position_json)
            if isinstance(pos, dict):
                if isinstance(pos.get("pageIndex"), int):
                    page_number = max(1, int(pos["pageIndex"]) + 1)
                rects = pos.get("rects")
                if isinstance(rects, list) and rects:
                    valid_rects = [
                        [float(c) for c in r[:4]]
                        for r in rects
                        if isinstance(r, (list, tuple)) and len(r) >= 4
                    ]
                    if valid_rects:
                        x0 = min(r[0] for r in valid_rects)
                        y0 = min(r[1] for r in valid_rects)
                        x1 = max(r[2] for r in valid_rects)
                        y1 = max(r[3] for r in valid_rects)
                        if max(abs(x0), abs(y0), abs(x1), abs(y1)) <= 1.0:
                            bbox = [
                                round(max(0.0, min(1.0, x0)), 6),
                                round(max(0.0, min(1.0, y0)), 6),
                                round(max(0.0, min(1.0, x1)), 6),
                                round(max(0.0, min(1.0, y1)), 6),
                            ]
                        else:
                            pw = max(float(pos.get("pageWidth") or 612.0), 1.0)
                            ph = max(float(pos.get("pageHeight") or 792.0), 1.0)
                            bbox = [
                                round(max(0.0, min(1.0, x0 / pw)), 6),
                                round(max(0.0, min(1.0, y0 / ph)), 6),
                                round(max(0.0, min(1.0, x1 / pw)), 6),
                                round(max(0.0, min(1.0, y1 / ph)), 6),
                            ]
        except (ValueError, TypeError):
            pass

    if page_number is None and sort_index:
        first_seg = sort_index.split("|", 1)[0].strip()
        if first_seg.isdigit():
            page_number = max(1, int(first_seg) + 1)

    if page_number is None and page_label and page_label.strip().isdigit():
        page_number = max(1, int(page_label.strip()))

    return page_number or 1, bbox


def load_readonly_zotero_sqlite_annotations(
    sqlite_path: Path,
    storage_keys: set[str] | None = None,
) -> list[ExtractedPdfAnnotation]:
    """Read Zotero 6/7 `itemAnnotations` from `zotero.sqlite` strictly read-only & immutable.

    Uses `sqlite3.connect(f"file:{sqlite_path}?mode=ro&immutable=1", uri=True)` so SQLite
    never creates `-wal`, `-shm`, or `-journal` files alongside the database.
    """
    db_path = Path(sqlite_path).expanduser().resolve()
    if not db_path.is_file():
        return []

    uri = f"file:{db_path}?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    try:
        tables = {
            str(r["name"])
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        if not {"itemAnnotations", "items"}.issubset(tables):
            return []

        has_attachments = "itemAttachments" in tables
        if has_attachments:
            query = """
                SELECT
                    ia.itemID AS item_id,
                    att_item.key AS storage_key,
                    COALESCE(att.path, '') AS attachment_path,
                    ia.type AS annot_type,
                    COALESCE(ia.authorName, '') AS author_name,
                    COALESCE(ia.text, '') AS highlighted_text,
                    COALESCE(ia.comment, '') AS author_comment,
                    COALESCE(ia.color, '') AS color_raw,
                    COALESCE(ia.pageLabel, '') AS page_label,
                    COALESCE(ia.sortIndex, '') AS sort_index,
                    COALESCE(ia.position, '') AS position_json
                FROM itemAnnotations ia
                JOIN items att_item ON att_item.itemID = ia.parentItemID
                LEFT JOIN itemAttachments att ON att.itemID = ia.parentItemID
                ORDER BY att_item.key, ia.sortIndex, ia.itemID
            """
        else:
            query = """
                SELECT
                    ia.itemID AS item_id,
                    att_item.key AS storage_key,
                    '' AS attachment_path,
                    ia.type AS annot_type,
                    COALESCE(ia.authorName, '') AS author_name,
                    COALESCE(ia.text, '') AS highlighted_text,
                    COALESCE(ia.comment, '') AS author_comment,
                    COALESCE(ia.color, '') AS color_raw,
                    COALESCE(ia.pageLabel, '') AS page_label,
                    COALESCE(ia.sortIndex, '') AS sort_index,
                    COALESCE(ia.position, '') AS position_json
                FROM itemAnnotations ia
                JOIN items att_item ON att_item.itemID = ia.parentItemID
                ORDER BY att_item.key, ia.sortIndex, ia.itemID
            """

        rows = conn.execute(query).fetchall()
    finally:
        conn.close()

    annotations: list[ExtractedPdfAnnotation] = []
    for row in rows:
        storage_key = str(row["storage_key"] or "").strip()
        if storage_keys is not None and storage_key not in storage_keys:
            continue

        raw_type = row["annot_type"]
        lookup_key: int | str = (
            raw_type
            if isinstance(raw_type, int)
            else (int(raw_type) if str(raw_type).isdigit() else str(raw_type).strip().lower())
        )
        type_name, type_code = _ZOTERO_SQLITE_TYPE_MAP.get(lookup_key, ("Highlight", 8))

        highlighted_text = str(row["highlighted_text"] or "").strip()
        author_comment = str(row["author_comment"] or "").strip()
        author_name = str(row["author_name"] or "").strip()
        color_hex = normalize_hex_color(str(row["color_raw"] or ""))
        semantic_tag = classify_highlight_color(color_hex)

        page_number, bbox = _parse_zotero_position(
            str(row["position_json"] or ""),
            str(row["sort_index"] or ""),
            str(row["page_label"] or ""),
        )

        att_path = str(row["attachment_path"] or "")
        file_name = att_path.removeprefix("storage:").strip() if att_path else f"{storage_key}.pdf"
        id_text = highlighted_text or author_comment
        annotation_id = compute_annotation_id(storage_key, page_number, bbox, id_text)

        annotations.append(
            ExtractedPdfAnnotation(
                annotation_id=annotation_id,
                pdf_path=att_path or f"zotero://storage/{storage_key}/{file_name}",
                file_name=file_name,
                storage_key=storage_key,
                paper_sha256=storage_key,
                page_number=page_number,
                annotation_type=type_name,
                annotation_type_code=type_code,
                highlighted_text=highlighted_text,
                surrounding_context=highlighted_text,
                color_hex=color_hex,
                semantic_tag=semantic_tag,
                bbox=bbox,
                author_comment=author_comment,
                author=author_name,
                extraction_source="zotero_sqlite",
            )
        )
    return annotations


def extract_zotero_corpus_highlights(
    zotero_dir: Path,
    zotero_sqlite_path: Path | None = None,
    limit: int | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Scan a Zotero PDF directory + optional read-only `zotero.sqlite` and return `(paper_rows, highlight_rows)`.

    Records run lineage via `observability.run_lineage.RunLineageRecorder().record_file_processing(...)`.
    """
    t0 = time.perf_counter()
    base_dir = Path(zotero_dir)
    manifest = load_zotero_manifest(base_dir / "MANIFEST.tsv")

    paper_rows: list[dict[str, Any]] = []
    highlight_rows: list[dict[str, Any]] = []
    seen_annotation_ids: set[str] = set()
    paper_by_storage_key: dict[str, dict[str, Any]] = {}

    if base_dir.is_dir():
        pdf_files = sorted(
            p
            for p in base_dir.rglob("*.pdf")
            if p.is_file() and p.name != "_.pdf" and not p.name.startswith(".") and p.stat().st_size > 0
        )
        if limit is not None:
            pdf_files = pdf_files[:limit]

        for pdf_path in pdf_files:
            entry = manifest.get(pdf_path.name)
            storage_key = entry.storage_key if entry else ""
            full_sha256 = compute_sha256(pdf_path)
            manifest_sha = entry.sha256 if entry and entry.sha256 else full_sha256[:12]

            annots = extract_pdf_annotations(
                pdf_path,
                storage_key=storage_key,
                paper_sha256=full_sha256,
            )
            tag_counts: dict[str, int] = {}
            for ann in annots:
                if ann.annotation_id not in seen_annotation_ids:
                    seen_annotation_ids.add(ann.annotation_id)
                    highlight_rows.append(ann.to_dict())
                    tag_counts[ann.semantic_tag] = tag_counts.get(ann.semantic_tag, 0) + 1

            paper_row: dict[str, Any] = {
                "file_path": str(pdf_path),
                "file_name": pdf_path.name,
                "storage_key": storage_key,
                "original_zotero_name": entry.original_zotero_name if entry else pdf_path.name,
                "sha256": manifest_sha,
                "file_hash": full_sha256,
                "annotation_count": len(annots),
                "semantic_tag_counts": tag_counts,
            }
            paper_rows.append(paper_row)
            if storage_key and storage_key not in paper_by_storage_key:
                paper_by_storage_key[storage_key] = paper_row

    if zotero_sqlite_path is not None and Path(zotero_sqlite_path).is_file():
        filter_keys = set(paper_by_storage_key.keys()) if paper_by_storage_key else None
        sqlite_annots = load_readonly_zotero_sqlite_annotations(
            Path(zotero_sqlite_path),
            storage_keys=filter_keys,
        )
        for ann in sqlite_annots:
            matched_paper = paper_by_storage_key.get(ann.storage_key)
            if matched_paper is not None:
                paper_sha = str(matched_paper["file_hash"])
                recomputed_id = compute_annotation_id(
                    paper_sha,
                    ann.page_number,
                    ann.bbox,
                    ann.highlighted_text or ann.author_comment,
                )
                row_dict = ann.to_dict()
                row_dict["annotation_id"] = recomputed_id
                row_dict["paper_sha256"] = paper_sha
                row_dict["pdf_path"] = str(matched_paper["file_path"])
                row_dict["file_name"] = str(matched_paper["file_name"])
                if recomputed_id not in seen_annotation_ids:
                    seen_annotation_ids.add(recomputed_id)
                    highlight_rows.append(row_dict)
                    matched_paper["annotation_count"] = int(matched_paper["annotation_count"]) + 1
                    tags = matched_paper["semantic_tag_counts"]
                    tags[ann.semantic_tag] = tags.get(ann.semantic_tag, 0) + 1
            elif ann.annotation_id not in seen_annotation_ids:
                seen_annotation_ids.add(ann.annotation_id)
                highlight_rows.append(ann.to_dict())

    duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    corpus_digest = hashlib.sha256(
        "|".join(str(r["file_hash"]) for r in paper_rows).encode("utf-8")
    ).hexdigest()

    try:
        RunLineageRecorder().record_file_processing(
            pipeline_stage="zotero_highlight_extraction",
            source_path=str(base_dir),
            source_sha256=corpus_digest,
            status="completed",
            jurisdiction="IE",
            subject_slug="zotero_research",
            converter_or_structured_fn="pdf_annotation_extractor.extract_zotero_corpus_highlights",
            duration_ms=duration_ms,
            output_table="leabharlann_zotero.zotero_highlights",
            rows_emitted=len(highlight_rows),
        )
    except Exception as exc:
        logger.warning("zotero_highlight_lineage_record_failed", error=str(exc))

    return paper_rows, highlight_rows


__all__ = [
    "CONTEXT_WINDOW_CHARS",
    "SUPPORTED_PDF_ANNOT_TYPES",
    "ExtractedPdfAnnotation",
    "ZoteroManifestEntry",
    "classify_highlight_color",
    "compute_annotation_id",
    "compute_sha256",
    "extract_pdf_annotations",
    "extract_pdf_annotations_from_bytes",
    "extract_zotero_corpus_highlights",
    "load_readonly_zotero_sqlite_annotations",
    "load_zotero_manifest",
    "normalize_hex_color",
    "rgb_to_hex",
]
