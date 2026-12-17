"""Pure PyMuPDF (`fitz`) Vector `/Ink` Completed Exam PDF Writer + Online Stroke Sidecar.

Embeds Apple Pencil strokes captured in the `/ipad-exams` browser canvas directly into
a clean copy of a blank SEC Leaving Certificate PDF booklet as standard PDF `/Ink`
annotations, and writes a companion `.strokes.json` sidecar preserving `(x, y, pressure, t_ms)`
trajectories for future online+offline Irish/English HTR modeling.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import pymupdf as fitz


@dataclass(frozen=True)
class ApplePencilStroke:
    page_number: int
    points: list[tuple[float, float, float, float]]  # (x_norm, y_norm, pressure, t_ms)
    color_hex: str = "#0d3b99"
    width_pt: float = 2.2
    tool: Literal["pen", "highlighter"] = "pen"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _hex_to_rgb_unit(color_hex: str) -> tuple[float, float, float]:
    cleaned = color_hex.strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(c * 2 for c in cleaned)
    if len(cleaned) != 6:
        return (0.05, 0.23, 0.6)
    try:
        r = int(cleaned[0:2], 16) / 255.0
        g = int(cleaned[2:4], 16) / 255.0
        b = int(cleaned[4:6], 16) / 255.0
        return (r, g, b)
    except ValueError:
        return (0.05, 0.23, 0.6)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_completed_exam_pdf(
    blank_pdf_path: Path | str,
    strokes: Sequence[ApplePencilStroke | dict[str, Any]],
    output_pdf_path: Path | str,
    *,
    save_stroke_sidecar: bool = True,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Embed Apple Pencil strokes as PDF `/Ink` annotations into a new completed exam artefact."""
    src = Path(blank_pdf_path)
    out = Path(output_pdf_path)
    if not src.is_file():
        raise FileNotFoundError(f"Blank exam PDF not found: {src}")

    normalized_strokes: list[ApplePencilStroke] = []
    for raw in strokes:
        if isinstance(raw, ApplePencilStroke):
            if len(raw.points) >= 2:
                normalized_strokes.append(raw)
        elif isinstance(raw, dict):
            raw_pts = raw.get("points") or []
            pts: list[tuple[float, float, float, float]] = []
            for p in raw_pts:
                if isinstance(p, (list, tuple)) and len(p) >= 2:
                    x = max(0.0, min(1.0, float(p[0])))
                    y = max(0.0, min(1.0, float(p[1])))
                    pr = float(p[2]) if len(p) >= 3 else 0.5
                    ts = float(p[3]) if len(p) >= 4 else 0.0
                    pts.append((x, y, pr, ts))
            if len(pts) >= 2:
                tool_val = "highlighter" if raw.get("tool") == "highlighter" else "pen"
                normalized_strokes.append(
                    ApplePencilStroke(
                        page_number=max(1, int(raw.get("page_number") or 1)),
                        points=pts,
                        color_hex=str(raw.get("color_hex") or "#0d3b99"),
                        width_pt=float(raw.get("width_pt") or (10.0 if tool_val == "highlighter" else 2.2)),
                        tool=tool_val,
                    )
                )

    out.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(str(src))
    pages_annotated: set[int] = set()
    annotations_written = 0

    try:
        for stroke in normalized_strokes:
            p_idx = stroke.page_number - 1
            if p_idx < 0 or p_idx >= len(doc):
                continue
            page = doc[p_idx]
            rect = page.rect
            pdf_pts = [
                (
                    float(rect.x0) + pt[0] * float(rect.width),
                    float(rect.y0) + pt[1] * float(rect.height),
                )
                for pt in stroke.points
            ]
            annot = page.add_ink_annot([pdf_pts])
            annot.set_colors(stroke=_hex_to_rgb_unit(stroke.color_hex))
            annot.set_border(width=max(0.5, float(stroke.width_pt)))
            annot.set_opacity(0.35 if stroke.tool == "highlighter" else 1.0)
            annot.update()
            pages_annotated.add(stroke.page_number)
            annotations_written += 1

        doc.save(str(out), garbage=3, deflate=True)
        page_count = len(doc)
    finally:
        doc.close()

    sidecar_path: str = ""
    if save_stroke_sidecar:
        sc = out.with_suffix(".strokes.json")
        sc_payload = {
            "version": 1,
            "blank_pdf_path": str(src),
            "completed_pdf_path": str(out),
            "saved_at": datetime.now(UTC).isoformat(),
            "metadata": metadata or {},
            "strokes": [s.to_dict() for s in normalized_strokes],
        }
        sc.write_text(json.dumps(sc_payload, ensure_ascii=False), encoding="utf-8")
        sidecar_path = str(sc)

    digest = _sha256_file(out)
    return {
        "ok": True,
        "artefact_id": digest[:16],
        "sha256": digest,
        "blank_pdf_path": str(src),
        "completed_pdf_path": str(out),
        "stroke_sidecar_path": sidecar_path,
        "page_count": page_count,
        "pages_annotated": sorted(pages_annotated),
        "annotations_written": annotations_written,
    }


__all__ = ["ApplePencilStroke", "write_completed_exam_pdf"]
