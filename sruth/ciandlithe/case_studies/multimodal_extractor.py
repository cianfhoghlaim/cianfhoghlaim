"""Zero-Egress Multimodal PDF OCR & Image/Screenshot VLM Extractor (`sruth/ciandlithe`).

Implements OpenSpec Phase 1 Tasks 2.1 and 2.2:
  - Task 2.1: Scanned PDF detection + PyMuPDF text-layer extraction with normalized bbox
    spans, falling back strictly to loopback `docling-serve` (:5001) -> `paddleocr` (:8891)
    -> `gemma-4-26B-A4B` (:8888).
  - Task 2.2: `.png`, `.jpg`, `.jpeg`, `.webp`, `.heic`, `.gif` decoding (Pillow + optional
    `pillow_heif`) with loopback `paddleocr` (:8891) + `gemma-4-E4B` (:8888) extraction.

Hard Security & Privacy Invariants:
  1. Every HTTP endpoint is validated via `assert_airgapped_endpoint()` BEFORE any request.
  2. Every `httpx.Client` is created with `trust_env=False` so HTTP(S)_PROXY env vars cannot
     leak PRIVATE_VAULT traffic off-host.
  3. Offline local servers never crash extraction; affected pages/images emit typed
     `MultimodalSpan` rows with `extraction_backend="offline_deferred"` and
     `is_ocr_required=True`.
"""
from __future__ import annotations

import base64
import hashlib
import importlib.util
import io
import os
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pymupdf as fitz
from PIL import Image


def _load_assert_airgapped_endpoint():
    """Load `assert_airgapped_endpoint` strictly from `sruth/ciandlithe/dlt_sources/common/named_destinations.py`."""
    target = Path(__file__).resolve().parents[1] / "dlt_sources" / "common" / "named_destinations.py"
    spec = importlib.util.spec_from_file_location("ciandlithe_named_destinations", target)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load {target}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.assert_airgapped_endpoint


assert_airgapped_endpoint = _load_assert_airgapped_endpoint()

try:
    import pillow_heif  # type: ignore[import-untyped]

    pillow_heif.register_heif_opener()
    HAS_PILLOW_HEIF = True
except Exception:
    HAS_PILLOW_HEIF = False

DEFAULT_DOCLING_URL = os.environ.get("DOCLING_URL", "http://127.0.0.1:5001")
DEFAULT_PADDLEOCR_URL = os.environ.get("PADDLEOCR_URL", "http://127.0.0.1:8891")
DEFAULT_GEMMA4_URL = os.environ.get("GEMMA4_URL", "http://127.0.0.1:8888/v1")

GEMMA4_PDF_MODEL = os.environ.get("GEMMA4_PDF_MODEL", "unsloth/gemma-4-26B-A4B-it-GGUF")
GEMMA4_IMAGE_MODEL = os.environ.get("GEMMA4_IMAGE_MODEL", "unsloth/gemma-4-E4B-it-GGUF")

SUPPORTED_IMAGE_EXTS: frozenset[str] = frozenset(
    {".png", ".jpg", ".jpeg", ".webp", ".heic", ".gif"}
)
HEIF_EXTS: frozenset[str] = frozenset({".heic", ".heif"})


@dataclass(frozen=True, slots=True)
class MultimodalSpan:
    """Typed row matching `ciandlithe_private.case_multimodal_spans`."""

    span_id: str
    artifact_id: str
    case_id: str
    sha256: str
    modality: str
    page_number: int | None
    start_ms: int | None
    end_ms: int | None
    speaker_label: str | None
    bbox_x0: float | None
    bbox_y0: float | None
    bbox_x1: float | None
    bbox_y1: float | None
    text_content: str
    extraction_backend: str
    confidence: float
    is_ocr_required: bool
    extracted_at_utc: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _normalize_bbox(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    width: float,
    height: float,
) -> tuple[float, float, float, float]:
    if width <= 0 or height <= 0:
        return (0.0, 0.0, 1.0, 1.0)
    return (
        round(_clamp01(x0 / width), 5),
        round(_clamp01(y0 / height), 5),
        round(_clamp01(x1 / width), 5),
        round(_clamp01(y1 / height), 5),
    )


def _make_span_id(
    artifact_id: str,
    modality: str,
    page_number: int | None,
    index: int,
    backend: str,
) -> str:
    key = f"{artifact_id}::{modality}::{page_number if page_number is not None else -1}::{index}::{backend}"
    return f"msp_{hashlib.sha256(key.encode('utf-8')).hexdigest()[:16]}"


def _chat_completions_url(base_url: str) -> str:
    clean = base_url.rstrip("/")
    if clean.endswith("/chat/completions"):
        return clean
    if clean.endswith("/v1"):
        return f"{clean}/chat/completions"
    return f"{clean}/v1/chat/completions"


def _validate_endpoints(
    *,
    docling_url: str | None = None,
    paddleocr_url: str | None = None,
    gemma4_url: str | None = None,
) -> None:
    if docling_url is not None:
        assert_airgapped_endpoint(docling_url)
    if paddleocr_url is not None:
        assert_airgapped_endpoint(paddleocr_url)
    if gemma4_url is not None:
        assert_airgapped_endpoint(gemma4_url)


def _open_image_normalized(image_path: Path) -> Image.Image:
    """Open `.png`/`.jpg`/`.jpeg`/`.webp`/`.heic`/`.gif` as an RGB Pillow Image."""
    suffix = image_path.suffix.lower()
    if suffix in HEIF_EXTS and not HAS_PILLOW_HEIF:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            proc = subprocess.run(
                ["sips", "-s", "format", "png", str(image_path), "--out", str(tmp_path)],
                capture_output=True,
                timeout=15,
                check=False,
            )
            if proc.returncode != 0 or not tmp_path.exists():
                raise RuntimeError(
                    f"Unable to decode HEIC image without pillow_heif: {image_path.name}"
                )
            with Image.open(tmp_path) as im:
                return im.convert("RGB")
        finally:
            tmp_path.unlink(missing_ok=True)
    with Image.open(image_path) as im:
        return im.convert("RGB")


def _encode_image_png_bytes(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def _call_docling_pdf(
    client: httpx.Client,
    docling_url: str,
    pdf_path: Path,
) -> list[tuple[int | None, str, float]]:
    """Call local `docling-serve :5001` and return `(page_number, text, confidence)` items."""
    endpoint = f"{docling_url.rstrip('/')}/v1/convert/file"
    with pdf_path.open("rb") as fh:
        resp = client.post(
            endpoint,
            files={"files": (pdf_path.name, fh, "application/pdf")},
        )
    resp.raise_for_status()
    payload = resp.json()
    doc = payload.get("document") or payload
    md_text = str(doc.get("md_content") or doc.get("text") or "").strip()
    if md_text:
        return [(None, md_text, 0.9)]
    return []


def _call_paddleocr_png(
    client: httpx.Client,
    paddleocr_url: str,
    png_bytes: bytes,
    filename: str,
    width: int,
    height: int,
) -> list[tuple[tuple[float, float, float, float], str, float]]:
    """Call local `paddleocr :8891` and return `(norm_bbox, text, confidence)` tuples."""
    endpoint = f"{paddleocr_url.rstrip('/')}/ocr"
    resp = client.post(
        endpoint,
        files={"file": (filename, png_bytes, "image/png")},
    )
    resp.raise_for_status()
    payload = resp.json()
    items = payload.get("results") or payload.get("lines") or payload.get("data") or []
    spans: list[tuple[tuple[float, float, float, float], str, float]] = []
    if isinstance(items, list):
        for entry in items:
            if isinstance(entry, str) and entry.strip():
                spans.append(((0.0, 0.0, 1.0, 1.0), entry.strip(), 0.85))
                continue
            if not isinstance(entry, dict):
                continue
            text = str(entry.get("text") or entry.get("content") or "").strip()
            if not text:
                continue
            conf = float(entry.get("confidence", entry.get("score", 0.85)))
            raw_bbox = entry.get("bbox") or entry.get("box")
            if isinstance(raw_bbox, (list, tuple)) and len(raw_bbox) == 4:
                if all(isinstance(v, (int, float)) for v in raw_bbox):
                    x0, y0, x1, y1 = (float(v) for v in raw_bbox)
                    if max(x0, y0, x1, y1) <= 1.0:
                        norm = (_clamp01(x0), _clamp01(y0), _clamp01(x1), _clamp01(y1))
                    else:
                        norm = _normalize_bbox(x0, y0, x1, y1, float(width), float(height))
                else:
                    norm = (0.0, 0.0, 1.0, 1.0)
            else:
                norm = (0.0, 0.0, 1.0, 1.0)
            spans.append((norm, text, conf))
    elif isinstance(payload.get("text"), str) and payload["text"].strip():
        spans.append(((0.0, 0.0, 1.0, 1.0), payload["text"].strip(), 0.85))
    return spans


def _call_gemma4_vlm_png(
    client: httpx.Client,
    gemma4_url: str,
    model: str,
    png_bytes: bytes,
    prompt: str,
) -> str:
    """Call loopback Unsloth Studio Gemma 4 OpenAI-compatible vision endpoint."""
    endpoint = _chat_completions_url(gemma4_url)
    b64 = base64.b64encode(png_bytes).decode("ascii")
    resp = client.post(
        endpoint,
        json={
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{b64}"},
                        },
                    ],
                }
            ],
            "temperature": 0.1,
            "max_tokens": 512,
        },
    )
    resp.raise_for_status()
    payload = resp.json()
    choices = payload.get("choices") or []
    if not choices:
        return ""
    return str(choices[0].get("message", {}).get("content") or "").strip()


def detect_scanned_pdf(pdf_path: Path | str, char_threshold: int = 20) -> bool:
    """Return True if a PDF is scanned/image-only (mean text chars/page < char_threshold)."""
    path = Path(pdf_path)
    doc = fitz.open(str(path))
    try:
        if len(doc) == 0:
            return False
        total_chars = sum(len(page.get_text("text").strip()) for page in doc)
        return (total_chars / len(doc)) < char_threshold
    finally:
        doc.close()


def extract_pdf_multimodal_spans(
    pdf_path: Path | str,
    artifact_id: str,
    case_id: str,
    sha256: str,
    *,
    docling_url: str = DEFAULT_DOCLING_URL,
    paddleocr_url: str = DEFAULT_PADDLEOCR_URL,
    gemma4_url: str = DEFAULT_GEMMA4_URL,
    char_threshold: int = 20,
    ocr_dpi: int = 150,
    timeout_s: float = 8.0,
) -> list[MultimodalSpan]:
    """Extract text-layer and zero-egress OCR spans from a PDF file.

    Text-layer pages are extracted with PyMuPDF normalized block bboxes.
    Scanned pages fall back strictly to local:
      1. `docling-serve` (:5001)
      2. `paddleocr` (:8891)
      3. `gemma-4-26B-A4B` (:8888)
    If all local OCR backends are offline, emits `extraction_backend="offline_deferred"`
    with `is_ocr_required=True` without raising.
    """
    _validate_endpoints(
        docling_url=docling_url,
        paddleocr_url=paddleocr_url,
        gemma4_url=gemma4_url,
    )
    path = Path(pdf_path)
    now_iso = _utc_now()
    spans: list[MultimodalSpan] = []
    scanned_pages: list[int] = []

    doc = fitz.open(str(path))
    try:
        for page_idx in range(len(doc)):
            page_num = page_idx + 1
            page = doc[page_idx]
            full_text = page.get_text("text").strip()
            rect = page.rect
            pw, ph = float(rect.width), float(rect.height)

            if len(full_text) >= char_threshold:
                blocks = page.get_text("blocks")
                emitted = 0
                for blk_idx, blk in enumerate(blocks):
                    if len(blk) < 7 or int(blk[6]) != 0:
                        continue
                    blk_text = str(blk[4] or "").strip()
                    if not blk_text:
                        continue
                    x0, y0, x1, y1 = _normalize_bbox(blk[0], blk[1], blk[2], blk[3], pw, ph)
                    spans.append(
                        MultimodalSpan(
                            span_id=_make_span_id(artifact_id, "pdf_text", page_num, blk_idx, "pymupdf_text_layer"),
                            artifact_id=artifact_id,
                            case_id=case_id,
                            sha256=sha256,
                            modality="pdf_text",
                            page_number=page_num,
                            start_ms=None,
                            end_ms=None,
                            speaker_label=None,
                            bbox_x0=x0,
                            bbox_y0=y0,
                            bbox_x1=x1,
                            bbox_y1=y1,
                            text_content=blk_text,
                            extraction_backend="pymupdf_text_layer",
                            confidence=1.0,
                            is_ocr_required=False,
                            extracted_at_utc=now_iso,
                        )
                    )
                    emitted += 1
                if emitted == 0:
                    spans.append(
                        MultimodalSpan(
                            span_id=_make_span_id(artifact_id, "pdf_text", page_num, 0, "pymupdf_text_layer"),
                            artifact_id=artifact_id,
                            case_id=case_id,
                            sha256=sha256,
                            modality="pdf_text",
                            page_number=page_num,
                            start_ms=None,
                            end_ms=None,
                            speaker_label=None,
                            bbox_x0=0.0,
                            bbox_y0=0.0,
                            bbox_x1=1.0,
                            bbox_y1=1.0,
                            text_content=full_text,
                            extraction_backend="pymupdf_text_layer",
                            confidence=1.0,
                            is_ocr_required=False,
                            extracted_at_utc=now_iso,
                        )
                    )
            else:
                scanned_pages.append(page_idx)

        if not scanned_pages:
            return spans

        with httpx.Client(trust_env=False, timeout=timeout_s) as client:
            # 1. Try docling-serve once for the PDF when any pages need OCR
            docling_handled = False
            try:
                docling_items = _call_docling_pdf(client, docling_url, path)
                if docling_items:
                    for idx, (pg_num, text, conf) in enumerate(docling_items):
                        spans.append(
                            MultimodalSpan(
                                span_id=_make_span_id(artifact_id, "pdf_ocr", pg_num, idx, "docling_serve_5001"),
                                artifact_id=artifact_id,
                                case_id=case_id,
                                sha256=sha256,
                                modality="pdf_ocr",
                                page_number=pg_num,
                                start_ms=None,
                                end_ms=None,
                                speaker_label=None,
                                bbox_x0=0.0,
                                bbox_y0=0.0,
                                bbox_x1=1.0,
                                bbox_y1=1.0,
                                text_content=text,
                                extraction_backend="docling_serve_5001",
                                confidence=conf,
                                is_ocr_required=True,
                                extracted_at_utc=now_iso,
                            )
                        )
                    docling_handled = True
            except Exception:
                docling_handled = False

            if docling_handled:
                return spans

            # 2. Per-page fallback: paddleocr (:8891) -> gemma-4-26B-A4B (:8888) -> offline_deferred
            for page_idx in scanned_pages:
                page_num = page_idx + 1
                page = doc[page_idx]
                pix = page.get_pixmap(dpi=ocr_dpi)
                png_bytes = pix.tobytes("png")
                w, h = pix.width, pix.height

                page_resolved = False
                try:
                    ocr_items = _call_paddleocr_png(
                        client,
                        paddleocr_url,
                        png_bytes,
                        f"{path.stem}_p{page_num}.png",
                        w,
                        h,
                    )
                    if ocr_items:
                        for idx, (bbox, text, conf) in enumerate(ocr_items):
                            spans.append(
                                MultimodalSpan(
                                    span_id=_make_span_id(artifact_id, "pdf_ocr", page_num, idx, "paddleocr_8891"),
                                    artifact_id=artifact_id,
                                    case_id=case_id,
                                    sha256=sha256,
                                    modality="pdf_ocr",
                                    page_number=page_num,
                                    start_ms=None,
                                    end_ms=None,
                                    speaker_label=None,
                                    bbox_x0=bbox[0],
                                    bbox_y0=bbox[1],
                                    bbox_x1=bbox[2],
                                    bbox_y1=bbox[3],
                                    text_content=text,
                                    extraction_backend="paddleocr_8891",
                                    confidence=conf,
                                    is_ocr_required=True,
                                    extracted_at_utc=now_iso,
                                )
                            )
                        page_resolved = True
                except Exception:
                    page_resolved = False

                if page_resolved:
                    continue

                try:
                    vlm_text = _call_gemma4_vlm_png(
                        client,
                        gemma4_url,
                        GEMMA4_PDF_MODEL,
                        png_bytes,
                        "Transcribe all legible text on this scanned legal/medical document page verbatim.",
                    )
                    if vlm_text:
                        spans.append(
                            MultimodalSpan(
                                span_id=_make_span_id(artifact_id, "pdf_vlm", page_num, 0, "gemma4_26b_8888"),
                                artifact_id=artifact_id,
                                case_id=case_id,
                                sha256=sha256,
                                modality="pdf_vlm",
                                page_number=page_num,
                                start_ms=None,
                                end_ms=None,
                                speaker_label=None,
                                bbox_x0=0.0,
                                bbox_y0=0.0,
                                bbox_x1=1.0,
                                bbox_y1=1.0,
                                text_content=vlm_text,
                                extraction_backend="gemma4_26b_8888",
                                confidence=0.8,
                                is_ocr_required=True,
                                extracted_at_utc=now_iso,
                            )
                        )
                        page_resolved = True
                except Exception:
                    page_resolved = False

                if not page_resolved:
                    spans.append(
                        MultimodalSpan(
                            span_id=_make_span_id(artifact_id, "pdf_ocr", page_num, 0, "offline_deferred"),
                            artifact_id=artifact_id,
                            case_id=case_id,
                            sha256=sha256,
                            modality="pdf_ocr",
                            page_number=page_num,
                            start_ms=None,
                            end_ms=None,
                            speaker_label=None,
                            bbox_x0=0.0,
                            bbox_y0=0.0,
                            bbox_x1=1.0,
                            bbox_y1=1.0,
                            text_content="",
                            extraction_backend="offline_deferred",
                            confidence=0.0,
                            is_ocr_required=True,
                            extracted_at_utc=now_iso,
                        )
                    )
    finally:
        doc.close()

    return spans


def extract_image_multimodal_spans(
    image_path: Path | str,
    artifact_id: str,
    case_id: str,
    sha256: str,
    *,
    paddleocr_url: str = DEFAULT_PADDLEOCR_URL,
    gemma4_url: str = DEFAULT_GEMMA4_URL,
    timeout_s: float = 8.0,
) -> list[MultimodalSpan]:
    """Extract OCR & VLM spans from `.png`/`.jpg`/`.jpeg`/`.webp`/`.heic`/`.gif`.

    Normalizes via Pillow (+ optional `pillow_heif` / macOS `sips` fallback for HEIC),
    then calls loopback `paddleocr` (:8891) and `gemma-4-E4B` (:8888) with
    `trust_env=False`. Falls back gracefully to `extraction_backend="offline_deferred"`.
    """
    _validate_endpoints(paddleocr_url=paddleocr_url, gemma4_url=gemma4_url)
    path = Path(image_path)
    ext = path.suffix.lower()
    if ext not in SUPPORTED_IMAGE_EXTS:
        raise ValueError(
            f"Unsupported image extension {ext!r} for {path.name}; "
            f"supported: {sorted(SUPPORTED_IMAGE_EXTS)}"
        )

    now_iso = _utc_now()
    try:
        image = _open_image_normalized(path)
    except (OSError, ValueError, RuntimeError):
        return [
            MultimodalSpan(
                span_id=_make_span_id(artifact_id, "image_ocr", 1, 0, "unreadable_image"),
                artifact_id=artifact_id,
                case_id=case_id,
                sha256=sha256,
                modality="image_ocr",
                page_number=1,
                start_ms=None,
                end_ms=None,
                speaker_label=None,
                bbox_x0=0.0,
                bbox_y0=0.0,
                bbox_x1=1.0,
                bbox_y1=1.0,
                text_content="",
                extraction_backend="unreadable_image",
                confidence=0.0,
                is_ocr_required=False,
                extracted_at_utc=now_iso,
            )
        ]
    width, height = image.size
    png_bytes = _encode_image_png_bytes(image)

    spans: list[MultimodalSpan] = []
    with httpx.Client(trust_env=False, timeout=timeout_s) as client:
        # 1. Loopback PaddleOCR (:8891)
        try:
            ocr_items = _call_paddleocr_png(
                client,
                paddleocr_url,
                png_bytes,
                f"{path.stem}.png",
                width,
                height,
            )
            for idx, (bbox, text, conf) in enumerate(ocr_items):
                spans.append(
                    MultimodalSpan(
                        span_id=_make_span_id(artifact_id, "image_ocr", 1, idx, "paddleocr_8891"),
                        artifact_id=artifact_id,
                        case_id=case_id,
                        sha256=sha256,
                        modality="image_ocr",
                        page_number=1,
                        start_ms=None,
                        end_ms=None,
                        speaker_label=None,
                        bbox_x0=bbox[0],
                        bbox_y0=bbox[1],
                        bbox_x1=bbox[2],
                        bbox_y1=bbox[3],
                        text_content=text,
                        extraction_backend="paddleocr_8891",
                        confidence=conf,
                        is_ocr_required=True,
                        extracted_at_utc=now_iso,
                    )
                )
        except Exception:
            pass

        # 2. Loopback Gemma 4 E4B VLM (:8888)
        try:
            vlm_text = _call_gemma4_vlm_png(
                client,
                gemma4_url,
                GEMMA4_IMAGE_MODEL,
                png_bytes,
                "Extract any visible text verbatim and briefly describe what this screenshot or photograph shows.",
            )
            if vlm_text:
                spans.append(
                    MultimodalSpan(
                        span_id=_make_span_id(artifact_id, "image_vlm", 1, 0, "gemma4_e4b_8888"),
                        artifact_id=artifact_id,
                        case_id=case_id,
                        sha256=sha256,
                        modality="image_vlm",
                        page_number=1,
                        start_ms=None,
                        end_ms=None,
                        speaker_label=None,
                        bbox_x0=0.0,
                        bbox_y0=0.0,
                        bbox_x1=1.0,
                        bbox_y1=1.0,
                        text_content=vlm_text,
                        extraction_backend="gemma4_e4b_8888",
                        confidence=0.8,
                        is_ocr_required=True,
                        extracted_at_utc=now_iso,
                    )
                )
        except Exception:
            pass

    if not spans:
        tess_txt = _call_local_tesseract_png(png_bytes)
        if tess_txt:
            spans.append(
                MultimodalSpan(
                    span_id=_make_span_id(artifact_id, "image_ocr", 1, 0, "tesseract_local"),
                    artifact_id=artifact_id,
                    case_id=case_id,
                    sha256=sha256,
                    modality="image_ocr",
                    page_number=1,
                    start_ms=None,
                    end_ms=None,
                    speaker_label=None,
                    bbox_x0=0.0,
                    bbox_y0=0.0,
                    bbox_x1=1.0,
                    bbox_y1=1.0,
                    text_content=tess_txt[:4000],
                    extraction_backend="tesseract_local",
                    confidence=0.82,
                    is_ocr_required=False,
                    extracted_at_utc=now_iso,
                )
            )

    if not spans:
        spans.append(
            MultimodalSpan(
                span_id=_make_span_id(artifact_id, "image_ocr", 1, 0, "offline_deferred"),
                artifact_id=artifact_id,
                case_id=case_id,
                sha256=sha256,
                modality="image_ocr",
                page_number=1,
                start_ms=None,
                end_ms=None,
                speaker_label=None,
                bbox_x0=0.0,
                bbox_y0=0.0,
                bbox_x1=1.0,
                bbox_y1=1.0,
                text_content="",
                extraction_backend="offline_deferred",
                confidence=0.0,
                is_ocr_required=True,
                extracted_at_utc=now_iso,
            )
        )

    return spans


def extract_docx_multimodal_spans(
    docx_path: Path | str,
    *,
    artifact_id: str,
    case_id: str,
    sha256: str,
    max_spans: int = 2000,
) -> list[MultimodalSpan]:
    """Extract paragraph & table text spans from a `.docx` file strictly locally."""
    path = Path(docx_path)
    now_iso = _utc_now()
    spans: list[MultimodalSpan] = []
    try:
        import docx  # type: ignore[import-untyped]

        doc = docx.Document(str(path))
    except Exception:
        return spans

    idx = 0
    for par in doc.paragraphs:
        if idx >= max_spans:
            break
        txt = (par.text or "").strip()
        if not txt:
            continue
        spans.append(
            MultimodalSpan(
                span_id=_make_span_id(artifact_id, "docx_text", (idx // 25) + 1, idx, "python_docx_local"),
                artifact_id=artifact_id,
                case_id=case_id,
                sha256=sha256,
                modality="docx_text",
                page_number=(idx // 25) + 1,
                start_ms=None,
                end_ms=None,
                speaker_label=None,
                bbox_x0=0.0,
                bbox_y0=0.0,
                bbox_x1=1.0,
                bbox_y1=1.0,
                text_content=txt[:4000],
                extraction_backend="python_docx_local",
                confidence=0.98,
                is_ocr_required=False,
                extracted_at_utc=now_iso,
            )
        )
        idx += 1

    for tbl in doc.tables:
        for row in tbl.rows:
            if idx >= max_spans:
                break
            cells = [c.text.strip().replace("\n", " ") for c in row.cells if c.text and c.text.strip()]
            if not cells:
                continue
            txt = " | ".join(cells)
            spans.append(
                MultimodalSpan(
                    span_id=_make_span_id(artifact_id, "docx_table", (idx // 25) + 1, idx, "python_docx_local"),
                    artifact_id=artifact_id,
                    case_id=case_id,
                    sha256=sha256,
                    modality="docx_table",
                    page_number=(idx // 25) + 1,
                    start_ms=None,
                    end_ms=None,
                    speaker_label=None,
                    bbox_x0=0.0,
                    bbox_y0=0.0,
                    bbox_x1=1.0,
                    bbox_y1=1.0,
                    text_content=txt[:4000],
                    extraction_backend="python_docx_local",
                    confidence=0.95,
                    is_ocr_required=False,
                    extracted_at_utc=now_iso,
                )
            )
            idx += 1

    return spans


def extract_text_note_multimodal_spans(
    text_path: Path | str,
    *,
    artifact_id: str,
    case_id: str,
    sha256: str,
    chunk_chars: int = 1800,
    max_spans: int = 500,
) -> list[MultimodalSpan]:
    """Extract paragraph/chunk spans from `.md`, `.txt`, or extensionless UTF-8 notes."""
    path = Path(text_path)
    now_iso = _utc_now()
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    raw = raw.strip()
    if not raw:
        return []

    spans: list[MultimodalSpan] = []
    for idx in range(0, min(len(raw), max_spans * chunk_chars), chunk_chars):
        chunk = raw[idx : idx + chunk_chars].strip()
        if not chunk:
            continue
        pno = (idx // chunk_chars) + 1
        spans.append(
            MultimodalSpan(
                span_id=_make_span_id(artifact_id, "text_note", pno, pno, "utf8_text_local"),
                artifact_id=artifact_id,
                case_id=case_id,
                sha256=sha256,
                modality="text_note",
                page_number=pno,
                start_ms=None,
                end_ms=None,
                speaker_label=None,
                bbox_x0=0.0,
                bbox_y0=0.0,
                bbox_x1=1.0,
                bbox_y1=1.0,
                text_content=chunk,
                extraction_backend="utf8_text_local",
                confidence=1.0,
                is_ocr_required=False,
                extracted_at_utc=now_iso,
            )
        )
    return spans


def _resolve_tesseract_bin() -> str | None:
    import shutil

    found = shutil.which("tesseract")
    if found:
        return found
    hb = Path("/opt/homebrew/bin/tesseract")
    return str(hb) if hb.is_file() else None


def _call_local_tesseract_png(png_bytes: bytes, *, timeout_s: float = 15.0) -> str:
    """Run offline local Tesseract OCR on PNG bytes with zero network activity."""
    tess = _resolve_tesseract_bin()
    if not tess or not png_bytes:
        return ""
    try:
        with tempfile.TemporaryDirectory(prefix="ciandlithe_tess_") as tmpd:
            img_p = Path(tmpd) / "page.png"
            img_p.write_bytes(png_bytes)
            proc = subprocess.run(
                [tess, str(img_p), "stdout", "--psm", "6"],
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
            if proc.returncode == 0:
                return (proc.stdout or "").strip()
    except Exception:
        return ""
    return ""


def extract_pdf_local_fast_spans(
    pdf_path: Path | str,
    *,
    artifact_id: str,
    case_id: str,
    sha256: str,
    max_pages: int = 80,
    ocr_scanned_pages: bool = True,
    max_ocr_pages: int = 8,
) -> list[MultimodalSpan]:
    """Fast zero-egress PDF text-layer extractor with offline local Tesseract fallback."""
    path = Path(pdf_path)
    now_iso = _utc_now()
    spans: list[MultimodalSpan] = []
    try:
        doc = fitz.open(str(path))
    except Exception:
        return spans

    ocr_used = 0
    try:
        for p_idx in range(min(len(doc), max_pages)):
            page = doc[p_idx]
            pno = p_idx + 1
            txt = (page.get_text("text") or "").strip()
            if len(txt) >= 20:
                spans.append(
                    MultimodalSpan(
                        span_id=_make_span_id(artifact_id, "pdf_text", pno, 0, "pymupdf_local"),
                        artifact_id=artifact_id,
                        case_id=case_id,
                        sha256=sha256,
                        modality="pdf_text",
                        page_number=pno,
                        start_ms=None,
                        end_ms=None,
                        speaker_label=None,
                        bbox_x0=0.0,
                        bbox_y0=0.0,
                        bbox_x1=1.0,
                        bbox_y1=1.0,
                        text_content=txt[:4000],
                        extraction_backend="pymupdf_local",
                        confidence=0.99,
                        is_ocr_required=False,
                        extracted_at_utc=now_iso,
                    )
                )
            elif ocr_scanned_pages and ocr_used < max_ocr_pages:
                ocr_used += 1
                pix = page.get_pixmap(dpi=180)
                ocr_txt = _call_local_tesseract_png(pix.tobytes("png"))
                if ocr_txt:
                    spans.append(
                        MultimodalSpan(
                            span_id=_make_span_id(artifact_id, "pdf_ocr", pno, 0, "tesseract_local"),
                            artifact_id=artifact_id,
                            case_id=case_id,
                            sha256=sha256,
                            modality="pdf_ocr",
                            page_number=pno,
                            start_ms=None,
                            end_ms=None,
                            speaker_label=None,
                            bbox_x0=0.0,
                            bbox_y0=0.0,
                            bbox_x1=1.0,
                            bbox_y1=1.0,
                            text_content=ocr_txt[:4000],
                            extraction_backend="tesseract_local",
                            confidence=0.82,
                            is_ocr_required=False,
                            extracted_at_utc=now_iso,
                        )
                    )
    finally:
        doc.close()
    return spans


def _read_xlsx_text_stdlib(path: Path, max_cells: int = 1500) -> str:
    """Extract cell text from `.xlsx` using Python stdlib `zipfile` + `ElementTree`."""
    import xml.etree.ElementTree as ET
    import zipfile

    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    shared: list[str] = []
    lines: list[str] = []
    try:
        with zipfile.ZipFile(path, "r") as zf:
            if "xl/sharedStrings.xml" in zf.namelist():
                root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
                for si in root.findall(f"{ns}si"):
                    parts = [t.text or "" for t in si.iter(f"{ns}t")]
                    shared.append("".join(parts))
            sheet_names = sorted(n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
            cells_read = 0
            for sname in sheet_names[:6]:
                sroot = ET.fromstring(zf.read(sname))
                for row in sroot.iter(f"{ns}row"):
                    vals: list[str] = []
                    for c in row.findall(f"{ns}c"):
                        if cells_read >= max_cells:
                            break
                        ctype = c.attrib.get("t", "")
                        v_el = c.find(f"{ns}v")
                        is_el = c.find(f"{ns}is")
                        if ctype == "s" and v_el is not None and v_el.text and v_el.text.isdigit():
                            idx = int(v_el.text)
                            if 0 <= idx < len(shared):
                                vals.append(shared[idx].strip())
                        elif is_el is not None:
                            vals.append("".join(t.text or "" for t in is_el.iter(f"{ns}t")).strip())
                        elif v_el is not None and v_el.text:
                            vals.append(v_el.text.strip())
                        cells_read += 1
                    row_txt = " | ".join(v for v in vals if v)
                    if row_txt:
                        lines.append(row_txt)
    except Exception:
        return ""
    return "\n".join(lines)


def extract_structured_file_spans(
    file_path: Path | str,
    *,
    artifact_id: str,
    case_id: str,
    sha256: str,
    chunk_chars: int = 2000,
    max_spans: int = 60,
) -> list[MultimodalSpan]:
    """Extract readable text spans from `.json`, `.csv`, or `.xlsx` exhibits locally."""
    import csv
    import json

    path = Path(file_path)
    ext = path.suffix.lower()
    now_iso = _utc_now()
    text = ""
    try:
        if ext == ".json":
            raw = path.read_text(encoding="utf-8", errors="replace")
            try:
                obj = json.loads(raw)
                text = json.dumps(obj, indent=2, ensure_ascii=False)
            except json.JSONDecodeError:
                text = raw
        elif ext == ".csv":
            with path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
                reader = csv.reader(fh)
                rows = [" | ".join(c.strip() for c in r if c.strip()) for _, r in zip(range(500), reader)]
                text = "\n".join(r for r in rows if r)
        elif ext == ".xlsx":
            text = _read_xlsx_text_stdlib(path)
    except Exception:
        return []

    text = text.strip()
    if not text:
        return []

    spans: list[MultimodalSpan] = []
    for idx in range(0, min(len(text), max_spans * chunk_chars), chunk_chars):
        chunk = text[idx : idx + chunk_chars].strip()
        if not chunk:
            continue
        pno = (idx // chunk_chars) + 1
        spans.append(
            MultimodalSpan(
                span_id=_make_span_id(artifact_id, f"structured_{ext.lstrip('.')}", pno, pno, "structured_local"),
                artifact_id=artifact_id,
                case_id=case_id,
                sha256=sha256,
                modality="structured_data",
                page_number=pno,
                start_ms=None,
                end_ms=None,
                speaker_label=None,
                bbox_x0=0.0,
                bbox_y0=0.0,
                bbox_x1=1.0,
                bbox_y1=1.0,
                text_content=chunk,
                extraction_backend="structured_local",
                confidence=0.99,
                is_ocr_required=False,
                extracted_at_utc=now_iso,
            )
        )
    return spans


__all__ = [
    "DEFAULT_DOCLING_URL",
    "DEFAULT_GEMMA4_URL",
    "DEFAULT_PADDLEOCR_URL",
    "GEMMA4_IMAGE_MODEL",
    "GEMMA4_PDF_MODEL",
    "HAS_PILLOW_HEIF",
    "MultimodalSpan",
    "SUPPORTED_IMAGE_EXTS",
    "detect_scanned_pdf",
    "extract_docx_multimodal_spans",
    "extract_image_multimodal_spans",
    "extract_pdf_local_fast_spans",
    "extract_pdf_multimodal_spans",
    "extract_structured_file_spans",
    "extract_text_note_multimodal_spans",
]
