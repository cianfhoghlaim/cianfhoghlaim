"""Canonical Coordinate & Document Region Envelope.

Unifies all spatial region representations across the 5 Cianfhoghlaim ingestion
domains into a single Pydantic v2 contract:
  1. Education PDFs & iPad Dual-Layer Exams (Docling / Pydantic v2 / InkBoundingBox)
  2. Dúchas & HiddenHeritages HTR Manuscripts (line bboxes & polygon baselines)
  3. Deep Research Documents (PyMuPDF link rects & section anchors)
  4. Tertiary-Level Zotero PDFs (highlights, /Ink margins, sticky notes)
  5. Apple Photos Exports (document quads & vehicle license-plate crops)
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

DomainKind = Literal[
    "syllabus_provenance",
    "ipad_exams",
    "heritage_htr",
    "zotero",
    "deep_research",
    "apple_photos",
    "media_intel",
]

RegionRole = Literal[
    "relevant_text",
    "relevant_diagram",
    "irrelevant_filtered",
    "htr_line",
    "zotero_highlight",
    "zotero_ink_margin",
    "citation_link",
    "plate_crop",
    "document_quad",
    "ink_annotation",
    "custom",
]


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


class NormalizedBBox(BaseModel):
    """Normalized top-left-origin bounding box in ``[0.0, 1.0]`` page space."""

    x0: float = Field(..., ge=0.0, le=1.0)
    y0: float = Field(..., ge=0.0, le=1.0)
    x1: float = Field(..., ge=0.0, le=1.0)
    y1: float = Field(..., ge=0.0, le=1.0)

    @field_validator("x0", "y0", "x1", "y1", mode="before")
    @classmethod
    def _clamp_coord(cls, v: Any) -> float:
        return _clamp01(float(v))

    @classmethod
    def from_xywh(
        cls,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        percent: bool = False,
    ) -> NormalizedBBox:
        """Convert ``(x, y, w, h)`` (either 0..1 or 0..100 percent) to normalized bbox."""
        scale = 100.0 if percent else 1.0
        nx0 = _clamp01(x / scale)
        ny0 = _clamp01(y / scale)
        nx1 = _clamp01((x + w) / scale)
        ny1 = _clamp01((y + h) / scale)
        return cls(
            x0=min(nx0, nx1),
            y0=min(ny0, ny1),
            x1=max(nx0, nx1),
            y1=max(ny0, ny1),
        )

    @classmethod
    def from_pixel_box(
        cls,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        *,
        page_width: float,
        page_height: float,
    ) -> NormalizedBBox:
        """Convert pixel or PDF-point ``(x0, y0, x1, y1)`` to normalized ``[0, 1]``."""
        pw = max(float(page_width), 1.0)
        ph = max(float(page_height), 1.0)
        nx0 = _clamp01(x0 / pw)
        ny0 = _clamp01(y0 / ph)
        nx1 = _clamp01(x1 / pw)
        ny1 = _clamp01(y1 / ph)
        return cls(
            x0=min(nx0, nx1),
            y0=min(ny0, ny1),
            x1=max(nx0, nx1),
            y1=max(ny0, ny1),
        )

    @classmethod
    def from_legacy(
        cls,
        raw: Any,
        *,
        page_width: float | None = None,
        page_height: float | None = None,
    ) -> NormalizedBBox:
        """Normalize any legacy Cianfhoghlaim bbox dict/list into ``NormalizedBBox``."""
        if isinstance(raw, NormalizedBBox):
            return raw
        if isinstance(raw, (list, tuple)) and len(raw) == 4:
            x0, y0, x1, y1 = (float(v) for v in raw)
            if max(x0, y0, x1, y1) > 1.0 and page_width and page_height:
                return cls.from_pixel_box(x0, y0, x1, y1, page_width=page_width, page_height=page_height)
            return cls(x0=min(x0, x1), y0=min(y0, y1), x1=max(x0, x1), y1=max(y0, y1))
        if isinstance(raw, dict):
            if {"bbox_x_min", "bbox_y_min", "bbox_x_max", "bbox_y_max"}.issubset(raw):
                return cls.from_legacy(
                    [raw["bbox_x_min"], raw["bbox_y_min"], raw["bbox_x_max"], raw["bbox_y_max"]],
                    page_width=page_width,
                    page_height=page_height,
                )
            if {"x0", "y0", "x1", "y1"}.issubset(raw):
                return cls.from_legacy(
                    [raw["x0"], raw["y0"], raw["x1"], raw["y1"]],
                    page_width=page_width,
                    page_height=page_height,
                )
            if {"x", "y", "w", "h"}.issubset(raw):
                x, y, w, h = float(raw["x"]), float(raw["y"]), float(raw["w"]), float(raw["h"])
                if max(x + w, y + h) > 1.0:
                    if page_width and page_height and max(x + w, y + h) > 100.0:
                        return cls.from_pixel_box(x, y, x + w, y + h, page_width=page_width, page_height=page_height)
                    return cls.from_xywh(x, y, w, h, percent=True)
                return cls.from_xywh(x, y, w, h, percent=False)
        return cls(x0=0.0, y0=0.0, x1=1.0, y1=1.0)

    def to_list(self) -> list[float]:
        return [round(self.x0, 5), round(self.y0, 5), round(self.x1, 5), round(self.y1, 5)]

    def to_percent_css(self) -> dict[str, float]:
        return {
            "x": round(self.x0 * 100.0, 3),
            "y": round(self.y0 * 100.0, 3),
            "w": round(max(0.0, self.x1 - self.x0) * 100.0, 3),
            "h": round(max(0.0, self.y1 - self.y0) * 100.0, 3),
        }


class CanonicalRegion(BaseModel):
    """Single spatial region on a document page or image across any domain."""

    region_id: str
    domain: DomainKind
    source_path: str
    source_sha256: str = ""
    page_number: int = Field(default=1, ge=1)
    bbox: NormalizedBBox
    polygon: list[tuple[float, float]] | None = None
    kind: RegionRole = "relevant_text"
    semantic_tag: str = ""
    label: str = ""
    raw_text: str = ""
    edited_text: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    extractor_model: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class CandidateExtraction(BaseModel):
    """One model/extractor candidate output for side-by-side A/B comparison."""

    model_id: str
    extractor_kind: str = "ocr"
    text: str = ""
    structured_json: dict[str, Any] | None = None
    latency_ms: float | None = None
    cost_usd: float | None = None
    ragas_score: float | None = None


class DocumentPageFrame(BaseModel):
    """Complete render + overlay + candidate payload for the Document Workbench."""

    source_path: str
    source_sha256: str = ""
    page_number: int = Field(default=1, ge=1)
    page_count: int = Field(default=1, ge=1)
    width_px: int = 0
    height_px: int = 0
    render_url: str = ""
    regions: list[CanonicalRegion] = Field(default_factory=list)
    candidates: list[CandidateExtraction] = Field(default_factory=list)
    overlay_layers: dict[str, str] = Field(default_factory=dict)
