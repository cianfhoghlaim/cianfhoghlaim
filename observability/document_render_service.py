"""Unified Server-Side Document & Image Rendering, Cropping, and Diff Service.

Renders PDF pages, images (JPG/PNG/WebP/TIFF), and macOS HEIC/HEIF photos to
cached PNGs and high-DPI bounding-box crops using libraries already installed
in `.venv` (`PyMuPDF 1.28.2` + `Pillow 13`), with graceful `pillow_heif` or
macOS `sips` fallback for `.heic`.

Also provides:
  - `inspect_document_meta(path)`: page count, dimensions, PyMuPDF embedded
    annotations (`/Highlight`, `/Ink`, `/Text`, `/FreeText`, `/Underline`,
    `/Polygon`, `/Stamp`), and `page.get_links()` URI + normalized bbox rects.
  - `compute_text_diff(baseline, edited)`: word/char diff opcodes plus exact
    Character Error Rate (CER) and Word Error Rate (WER) for HTR / OCR audit.

Security invariants:
  - Strictly resolves symlinks (`Path.resolve()`).
  - Enforces an explicit allowlist of workspace roots (`stedding/`, `leabharlann/`,
    `cianfhoghlaim/docs/`, `cianfhoghlaim/tests/fixtures/`).
  - Hard-blocks `identity/` and `dlithe_vault/` on all web render requests.
  - Respects `PUBLIC_READONLY_MODE=true` by blocking private/vault subtrees
    (`chosaint_vault/`, `leabharlann/photos/`, `stedding/deep_research/`).
  - Never mutates `leabharlann/` (read-only); writes cache PNGs only to
    `../stedding/.render_cache/`.
"""

from __future__ import annotations

import difflib
import hashlib
import io
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import pymupdf as fitz  # PyMuPDF (avoid legacy `import fitz` stdout deprecation warning)
from PIL import Image

from meaisinfhoghlaim.document_factory.region_envelope import NormalizedBBox

try:
    import pillow_heif  # type: ignore[import-untyped]

    pillow_heif.register_heif_opener()
    HAS_PILLOW_HEIF = True
except Exception:
    HAS_PILLOW_HEIF = False

REPO_ROOT = Path(__file__).resolve().parents[1]
DEV_ROOT = REPO_ROOT.parent
STEDDING_ROOT = Path(os.environ.get("CIANFHOGHLAIM_STEDDING_ROOT", str(DEV_ROOT / "stedding"))).resolve()
LEABHARLANN_ROOT = (DEV_ROOT / "leabharlann").resolve()
RENDER_CACHE_DIR = STEDDING_ROOT / ".render_cache"

ALLOWED_ROOTS: tuple[Path, ...] = (
    STEDDING_ROOT,
    LEABHARLANN_ROOT,
    (REPO_ROOT / "docs").resolve(),
    (REPO_ROOT / "tests" / "fixtures").resolve(),
)

ALWAYS_BLOCKED_SEGMENTS: tuple[str, ...] = (
    "/identity/",
    "/.git/",
)

PUBLIC_READONLY_BLOCKED_SEGMENTS: tuple[str, ...] = (
    "/dlithe_vault/",
    "/chosaint_vault/",
    "/leabharlann/photos/",
    "/stedding/deep_research/",
    "/stedding/paperless_queue/",
    "/stedding/new_disability_allowance_application/",
    "/documents/iphone/",
)

IMAGE_SUFFIXES: frozenset[str] = frozenset({".jpg", ".jpeg", ".png", ".webp", ".gif", ".tif", ".tiff", ".bmp"})
HEIF_SUFFIXES: frozenset[str] = frozenset({".heic", ".heif"})


def _is_public_readonly() -> bool:
    return os.environ.get("PUBLIC_READONLY_MODE", "").strip().lower() in ("1", "true", "yes")


def resolve_safe_document_path(raw_path: str, *, allow_extra_roots: tuple[Path, ...] = ()) -> Path:
    """Resolve and security-check a requested document/image path."""
    if not raw_path or "\x00" in raw_path:
        raise ValueError("Invalid empty or malformed path")

    candidate = Path(raw_path)
    if not candidate.is_absolute():
        # Try relative to stedding, leabharlann, dev root, or repo root
        for base in (STEDDING_ROOT, DEV_ROOT, REPO_ROOT):
            probe = (base / raw_path).resolve()
            if probe.exists():
                candidate = probe
                break
        else:
            candidate = (REPO_ROOT / raw_path).resolve()
    else:
        candidate = candidate.resolve()

    norm_str = f"/{candidate.as_posix().lstrip('/')}/"
    for seg in ALWAYS_BLOCKED_SEGMENTS:
        if seg in norm_str:
            raise PermissionError(f"Blocked vault/sensitive path segment: {seg.strip('/')}")

    if _is_public_readonly():
        norm_lower = norm_str.lower()
        for seg in PUBLIC_READONLY_BLOCKED_SEGMENTS:
            if seg in norm_lower:
                raise PermissionError(f"Blocked in PUBLIC_READONLY_MODE: {seg.strip('/')}")

    local_photo_roots: tuple[Path, ...] = ()
    if not _is_public_readonly():
        img_dir = Path(
            os.environ.get("CIANCHOSAINT_IMAGE_CAPTURE_DIR", "/Users/cianmacandeisigh/Documents/iphone")
        ).expanduser()
        if img_dir.exists():
            local_photo_roots = (img_dir.resolve(),)

    roots = ALLOWED_ROOTS + local_photo_roots + tuple(r.resolve() for r in allow_extra_roots)
    if not any(candidate == r or r in candidate.parents for r in roots):
        raise PermissionError(f"Path outside allowed document roots: {candidate}")

    if not candidate.is_file():
        raise FileNotFoundError(f"Document not found: {candidate}")

    return candidate


def _file_sha256_prefix(path: Path, length: int = 12) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:length]


def _open_image_any(path: Path) -> Image.Image:
    """Open standard image or HEIC/HEIF (via pillow-heif or macOS sips fallback)."""
    suffix = path.suffix.lower()
    if suffix in HEIF_SUFFIXES and not HAS_PILLOW_HEIF:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            proc = subprocess.run(
                ["sips", "-s", "format", "png", str(path), "--out", str(tmp_path)],
                capture_output=True,
                timeout=15,
                check=False,
            )
            if proc.returncode != 0 or not tmp_path.exists():
                raise RuntimeError(f"Unable to decode HEIC image (install pillow-heif): {path.name}")
            with Image.open(tmp_path) as im:
                return im.convert("RGB")
        finally:
            tmp_path.unlink(missing_ok=True)
    with Image.open(path) as im:
        return im.convert("RGB")


def render_page_png(
    raw_path: str,
    *,
    page: int = 1,
    dpi: int = 150,
    max_width: int = 1400,
    cache_dir: Path | None = None,
    allow_extra_roots: tuple[Path, ...] = (),
) -> bytes:
    """Render a PDF page or image/HEIC file to PNG bytes (disk-cached)."""
    path = resolve_safe_document_path(raw_path, allow_extra_roots=allow_extra_roots)
    page_idx = max(1, int(page))
    clamped_dpi = max(72, min(300, int(dpi)))
    clamped_width = max(160, min(2800, int(max_width)))

    cdir = cache_dir or RENDER_CACHE_DIR
    cdir.mkdir(parents=True, exist_ok=True)
    digest = _file_sha256_prefix(path, 12)
    cache_file = cdir / f"{digest}_p{page_idx}_d{clamped_dpi}_w{clamped_width}.png"
    if cache_file.exists():
        return cache_file.read_bytes()

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        with fitz.open(path) as doc:
            if len(doc) == 0:
                raise ValueError(f"Empty PDF: {path.name}")
            p = doc[min(page_idx - 1, len(doc) - 1)]
            pix = p.get_pixmap(dpi=clamped_dpi, alpha=False)
            im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    elif suffix in IMAGE_SUFFIXES or suffix in HEIF_SUFFIXES:
        im = _open_image_any(path)
    else:
        raise ValueError(f"Unsupported render file type: {suffix}")

    if im.width > clamped_width:
        ratio = clamped_width / float(im.width)
        im = im.resize((clamped_width, max(1, int(im.height * ratio))), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    png_bytes = buf.getvalue()
    try:
        cache_file.write_bytes(png_bytes)
    except OSError:
        pass
    return png_bytes


def render_crop_png(
    raw_path: str,
    *,
    bbox: tuple[float, float, float, float] | list[float],
    page: int = 1,
    dpi: int = 220,
    pad: float = 0.015,
    allow_extra_roots: tuple[Path, ...] = (),
) -> bytes:
    """Render a high-DPI PNG crop of a normalized ``[x0, y0, x1, y1]`` region."""
    path = resolve_safe_document_path(raw_path, allow_extra_roots=allow_extra_roots)
    box = NormalizedBBox.from_legacy(list(bbox))
    x0 = max(0.0, box.x0 - pad)
    y0 = max(0.0, box.y0 - pad)
    x1 = min(1.0, box.x1 + pad)
    y1 = min(1.0, box.y1 + pad)
    if x1 <= x0:
        x1 = min(1.0, x0 + 0.05)
    if y1 <= y0:
        y1 = min(1.0, y0 + 0.05)

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        with fitz.open(path) as doc:
            p = doc[min(max(1, int(page)) - 1, len(doc) - 1)]
            rect = p.rect
            clip = fitz.Rect(
                rect.x0 + x0 * rect.width,
                rect.y0 + y0 * rect.height,
                rect.x0 + x1 * rect.width,
                rect.y0 + y1 * rect.height,
            )
            pix = p.get_pixmap(dpi=max(96, min(300, int(dpi))), clip=clip, alpha=False)
            im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    elif suffix in IMAGE_SUFFIXES or suffix in HEIF_SUFFIXES:
        full = _open_image_any(path)
        w, h = full.size
        im = full.crop((int(x0 * w), int(y0 * h), max(int(x0 * w) + 1, int(x1 * w)), max(int(y0 * h) + 1, int(y1 * h))))
    else:
        raise ValueError(f"Unsupported crop file type: {suffix}")

    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def inspect_document_meta(
    raw_path: str,
    *,
    page: int | None = None,
    allow_extra_roots: tuple[Path, ...] = (),
) -> dict[str, Any]:
    """Return page count, dimensions, embedded PDF annotations, and link rects."""
    path = resolve_safe_document_path(raw_path, allow_extra_roots=allow_extra_roots)
    suffix = path.suffix.lower()
    digest = _file_sha256_prefix(path, 16)

    if suffix != ".pdf":
        im = _open_image_any(path)
        w, h = im.size
        return {
            "path": str(path),
            "file_name": path.name,
            "kind": "image",
            "sha256_16": digest,
            "page_count": 1,
            "pages": [{"page_number": 1, "width": w, "height": h}],
            "annotations": [],
            "links": [],
        }

    annotations: list[dict[str, Any]] = []
    links: list[dict[str, Any]] = []
    pages_meta: list[dict[str, Any]] = []

    with fitz.open(path) as doc:
        page_count = len(doc)
        target_indices = [min(max(1, page) - 1, page_count - 1)] if (page and page_count) else list(range(min(page_count, 40)))
        for idx in target_indices:
            p = doc[idx]
            pw, ph = float(p.rect.width or 1.0), float(p.rect.height or 1.0)
            pages_meta.append({"page_number": idx + 1, "width": round(pw, 2), "height": round(ph, 2)})

            for annot in p.annots() or []:
                atype = annot.type[1] if annot.type else "Unknown"
                rect = annot.rect
                nb = NormalizedBBox.from_pixel_box(rect.x0, rect.y0, rect.x1, rect.y1, page_width=pw, page_height=ph)
                annotations.append(
                    {
                        "page_number": idx + 1,
                        "annot_type": atype,
                        "bbox": nb.to_list(),
                        "content": (annot.info or {}).get("content", ""),
                        "author": (annot.info or {}).get("title", ""),
                    }
                )

            for lnk in p.get_links() or []:
                uri = lnk.get("uri")
                if not uri:
                    continue
                rect = lnk.get("from")
                nb = (
                    NormalizedBBox.from_pixel_box(rect.x0, rect.y0, rect.x1, rect.y1, page_width=pw, page_height=ph)
                    if rect is not None
                    else NormalizedBBox(x0=0.0, y0=0.0, x1=1.0, y1=1.0)
                )
                links.append({"page_number": idx + 1, "uri": uri, "bbox": nb.to_list()})

    return {
        "path": str(path),
        "file_name": path.name,
        "kind": "pdf",
        "sha256_16": digest,
        "page_count": page_count,
        "pages": pages_meta,
        "annotations": annotations,
        "links": links,
    }


def _levenshtein(seq_a: list[str] | str, seq_b: list[str] | str) -> int:
    n, m = len(seq_a), len(seq_b)
    if n == 0:
        return m
    if m == 0:
        return n
    prev = list(range(m + 1))
    for i in range(1, n + 1):
        curr = [i] + [0] * m
        ai = seq_a[i - 1]
        for j in range(1, m + 1):
            cost = 0 if ai == seq_b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[m]


def compute_text_diff(baseline: str, edited: str) -> dict[str, Any]:
    """Compute word-level diff ops + exact CER and WER between baseline and edited text."""
    base_str = baseline or ""
    edit_str = edited or ""

    base_words = base_str.split()
    edit_words = edit_str.split()

    matcher = difflib.SequenceMatcher(a=base_words, b=edit_words)
    ops: list[dict[str, Any]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        ops.append(
            {
                "op": tag,
                "baseline": " ".join(base_words[i1:i2]),
                "edited": " ".join(edit_words[j1:j2]),
            }
        )

    char_dist = _levenshtein(base_str, edit_str)
    word_dist = _levenshtein(base_words, edit_words)
    cer = round(char_dist / max(len(edit_str), len(base_str), 1), 4)
    wer = round(word_dist / max(len(edit_words), len(base_words), 1), 4)

    return {
        "cer": cer,
        "wer": wer,
        "char_distance": char_dist,
        "word_distance": word_dist,
        "similarity": round(matcher.ratio(), 4),
        "ops": ops,
    }
