"""Scanned-PDF and iPad-annotated PDF detection for the Cianfhoghlaim OCR fanout layer.

Per the 2026-08-10-ocr-vision-activation-v1 openspec change + Track 3 iPad
Apple Pencil annotation guard.

This module provides:
- `ScannedPDFReport` — the dataclass returned by `is_scanned_pdf()`
- `is_scanned_pdf(path)` — the canonical entry point for detecting
  image-only or iPad-annotated PDFs that need multimodal VLM/OCR vs
  plain text-layer PDFs that don't
- `detect_pdf_kind(path)` — classifies a PDF into `"annotated"`,
  `"scanned"`, or `"born_digital"`
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import structlog

from meaisinfhoghlaim.document_factory.annotated_pdf_layer_separator import (
    has_handwritten_or_markup_annotations,
    page_has_handwritten_or_markup_annotations,
)

logger = structlog.get_logger(__name__)


def _resolve_ocr_vision_model(role: str = "primary") -> str:
    """Resolve the active multimodal OCR/VLM model key from `MODEL_REGISTRY`."""
    try:
        from cianfhoghlaim.model_registry import MODEL_REGISTRY

        return MODEL_REGISTRY.resolve("ocr_vision", role)
    except Exception:  # noqa: BLE001
        try:
            from meaisinfhoghlaim.models import MODEL_REGISTRY as _LOCAL_REGISTRY

            return _LOCAL_REGISTRY.resolve("ocr_vision", role)
        except Exception:  # noqa: BLE001
            return "docling-serve"


@dataclass(frozen=True)
class ScannedPDFReport:
    """The detection result for one PDF."""

    is_scanned: bool
    image_ratio: float
    avg_text_density: float
    recommended_backend: str
    page_count: int
    blank_page_count: int
    total_text_chars: int
    has_annotations: bool = False
    pdf_kind: str = "born_digital"


TEXT_DENSITY_THRESHOLD = 50
BLANK_PAGE_RATIO_THRESHOLD = 0.8
IMAGE_HEAVY_THRESHOLD = 0.5


def is_scanned_pdf(path: Path) -> ScannedPDFReport:
    """Detect whether a PDF requires OCR/VLM (scanned OR iPad-annotated) vs plain text-layer."""
    path = Path(path)
    try:
        import pymupdf  # type: ignore[import-not-found]
    except ImportError:
        logger.warning("pymupdf_not_available_for_scanned_detection", path=str(path))
        return ScannedPDFReport(False, 0.0, 0.0, "", 0, 0, 0)

    # Check disk-level annotations first if the file exists on disk
    annotated = has_handwritten_or_markup_annotations(path) if path.is_file() else False

    try:
        doc = pymupdf.open(str(path))
    except (OSError, ValueError, RuntimeError) as exc:  # noqa: BLE001
        logger.warning("scanned_detector_open_failed", path=str(path), error=str(exc))
        return ScannedPDFReport(False, 0.0, 0.0, "", 0, 0, 0)

    page_count = 0
    blank_page_count = 0
    total_text_chars = 0
    total_images = 0

    try:
        for page in doc:
            page_count += 1
            text = page.get_text() or ""
            if not text:
                blank_page_count += 1
            text_len = len(text)
            total_text_chars += text_len
            total_images += len(page.get_images())
            if not annotated and page_has_handwritten_or_markup_annotations(
                page, text_len=text_len
            ):
                annotated = True
    finally:
        doc.close()

    if page_count > 0:
        image_ratio = total_images / page_count
        avg_text_density = total_text_chars / page_count
        blank_page_ratio = blank_page_count / page_count
    else:
        image_ratio = 0.0
        avg_text_density = 0.0
        blank_page_ratio = 0.0

    low_text_scanned = (total_text_chars < TEXT_DENSITY_THRESHOLD) or (
        blank_page_ratio > BLANK_PAGE_RATIO_THRESHOLD
    )

    # Check annotations BEFORE routing high-text-density born-digital PDFs to plain get_text()!
    if annotated:
        is_scanned = True
        pdf_kind = "annotated"
        recommended_backend = _resolve_ocr_vision_model("primary")
    elif low_text_scanned:
        is_scanned = True
        pdf_kind = "scanned"
        if image_ratio > IMAGE_HEAVY_THRESHOLD:
            recommended_backend = _resolve_ocr_vision_model("primary")
        else:
            recommended_backend = "docling-serve"
    else:
        is_scanned = False
        pdf_kind = "born_digital"
        recommended_backend = ""

    if is_scanned:
        logger.info(
            "scanned_or_annotated_pdf_detected",
            path=str(path),
            pdf_kind=pdf_kind,
            has_annotations=annotated,
            page_count=page_count,
            blank_page_count=blank_page_count,
            total_text_chars=total_text_chars,
            image_ratio=round(image_ratio, 3),
            recommended_backend=recommended_backend,
        )

    return ScannedPDFReport(
        is_scanned=is_scanned,
        image_ratio=image_ratio,
        avg_text_density=avg_text_density,
        recommended_backend=recommended_backend,
        page_count=page_count,
        blank_page_count=blank_page_count,
        total_text_chars=total_text_chars,
        has_annotations=annotated,
        pdf_kind=pdf_kind,
    )


def detect_pdf_kind(path: Path) -> str:
    """Classify a PDF into `'annotated'`, `'scanned'`, or `'born_digital'`."""
    return is_scanned_pdf(Path(path)).pdf_kind


__all__ = ["ScannedPDFReport", "detect_pdf_kind", "is_scanned_pdf"]
