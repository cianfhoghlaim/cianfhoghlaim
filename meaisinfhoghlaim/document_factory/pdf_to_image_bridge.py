"""PDF page -> `ImageInput` multimodal adapter.

Renders a single PDF page to bytes and wraps it as an `ImageInput` from
`cianfhoghlaim.structured_output`, closing the gap documented in
`meaisinfhoghlaim/media_studio/fibo/assets.py::fibo_configs_from_syllabus_diagrams`:
`ExtractSyllabusDiagram` routes through `BIEPV3Vision` (LiteLLM / Unsloth Studio
-> Gemma 4 26B-A4B) with real rendered page images rather than text-only payloads.

Uses `pymupdf` directly (matching `dlt_sources/british_isles/republic_of_ireland/
education/_pdf_text.py::extract_pdf_text()`) so no external `poppler` binary or
cross-layer `sruth.shared` import is introduced.
"""

from __future__ import annotations

import base64
from pathlib import Path

import structlog

from cianfhoghlaim.structured_output import ImageInput

logger = structlog.get_logger(__name__)

DEFAULT_DPI = 200
DEFAULT_IMAGE_FORMAT = "png"
_MEDIA_TYPE_BY_FORMAT = {
    "png": "image/png",
    "jpeg": "image/jpeg",
    "jpg": "image/jpeg",
}


def render_pdf_page_to_bytes(
    pdf_path: Path,
    page_number: int,
    dpi: int = DEFAULT_DPI,
    image_format: str = DEFAULT_IMAGE_FORMAT,
) -> bytes | None:
    """Render one PDF page (1-indexed) to raw image bytes.

    Returns `None` (rather than raising) if `pymupdf` is unavailable or
    the page cannot be rendered — callers fall back to text-only extraction.
    """
    try:
        import pymupdf  # type: ignore[import-not-found]
    except ImportError:
        logger.warning("pymupdf_not_installed", page=page_number)
        return None

    try:
        doc = pymupdf.open(str(pdf_path))
        try:
            if not (1 <= page_number <= doc.page_count):
                logger.warning(
                    "page_number_out_of_range",
                    path=str(pdf_path),
                    page=page_number,
                    page_count=doc.page_count,
                )
                return None
            page = doc[page_number - 1]
            zoom = dpi / 72.0
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
            return pixmap.tobytes(image_format)
        finally:
            doc.close()
    except Exception as exc:
        logger.warning(
            "pdf_page_render_failed",
            path=str(pdf_path),
            page=page_number,
            error=str(exc),
        )
        return None


def render_pdf_page_to_data_uri(
    pdf_path: Path,
    page_number: int,
    dpi: int = DEFAULT_DPI,
    image_format: str = DEFAULT_IMAGE_FORMAT,
) -> str | None:
    """Render one PDF page and return a `data:<media-type>;base64,...` URI."""
    image_bytes = render_pdf_page_to_bytes(
        pdf_path, page_number, dpi=dpi, image_format=image_format
    )
    if image_bytes is None:
        return None
    media_type = _MEDIA_TYPE_BY_FORMAT.get(image_format.lower(), "image/png")
    b64 = base64.b64encode(image_bytes).decode("ascii")
    return f"data:{media_type};base64,{b64}"


def pdf_page_to_image_input(
    pdf_path: Path,
    page_number: int,
    dpi: int = DEFAULT_DPI,
    image_format: str = DEFAULT_IMAGE_FORMAT,
) -> ImageInput | None:
    """Render one PDF page and wrap it as an `ImageInput`.

    Returns `None` on any failure so callers can degrade gracefully to the
    `image=None` text-only path in `ExtractSyllabusDiagram`.
    """
    image_bytes = render_pdf_page_to_bytes(
        pdf_path, page_number, dpi=dpi, image_format=image_format
    )
    if image_bytes is None:
        return None

    media_type = _MEDIA_TYPE_BY_FORMAT.get(image_format.lower(), "image/png")
    b64 = base64.b64encode(image_bytes).decode("ascii")
    return ImageInput.from_base64(media_type, b64)


__all__ = [
    "DEFAULT_DPI",
    "ImageInput",
    "pdf_page_to_image_input",
    "render_pdf_page_to_bytes",
    "render_pdf_page_to_data_uri",
]
