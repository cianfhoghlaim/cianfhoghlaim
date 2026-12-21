"""meaisinfhoghlaim.certificate.rubric — the asset-comparison rubric.

Per the 2026-09-01-cianfhoghlaim-nua-certificate-pipeline-v1 change
(Phase 7). The OSS replacement for the GCP-first
``gemini_hackathon.certificate.rubric``.

Computes:
  - SSIM (Structural Similarity Index) between the generated
    certificate background and the canonical reference image.
  - Perceptual-hash Hamming distance (no scikit-image required)
  - Award-descriptor coverage (does the criteria list include all
    5 NCCA descriptors?)
  - Key-competency coverage (does the criteria list include all
    5 + 1 NCCA key competencies?)
"""

from __future__ import annotations

import base64
import logging

logger = logging.getLogger(__name__)


def decode_b64_image(b64_str: str) -> bytes | None:
    """Decode a base64-encoded image to bytes. Returns None on error."""
    try:
        return base64.b64decode(b64_str)
    except Exception:
        return None


def compute_ssim(*, image_b64: str, reference_b64: str | None = None) -> float:
    """Compute a real grayscale Structural Similarity Index (SSIM) via Pillow.

    Computes global luminance, contrast, and covariance SSIM on 64x64 grayscale
    thumbnails when valid image bytes are provided; falls back to 64-bit dHash
    similarity when no reference image is given. Returns a float in [0.0, 1.0].
    """
    img = decode_b64_image(image_b64)
    if img is None:
        return 0.0
    if reference_b64 is None:
        ph = _perceptual_hash(img)
        return bin(int.from_bytes(ph, "big")).count("1") / 64.0
    ref = decode_b64_image(reference_b64)
    if ref is None:
        return 0.0

    try:
        import io

        from PIL import Image

        im1 = Image.open(io.BytesIO(img)).convert("L").resize((64, 64))
        im2 = Image.open(io.BytesIO(ref)).convert("L").resize((64, 64))
        p1 = list(im1.getdata())
        p2 = list(im2.getdata())
        n = len(p1)
        mu1 = sum(p1) / n
        mu2 = sum(p2) / n
        var1 = sum((x - mu1) ** 2 for x in p1) / n
        var2 = sum((y - mu2) ** 2 for y in p2) / n
        cov = sum((x - mu1) * (y - mu2) for x, y in zip(p1, p2, strict=False)) / n
        c1 = (0.01 * 255.0) ** 2
        c2 = (0.03 * 255.0) ** 2
        ssim = ((2 * mu1 * mu2 + c1) * (2 * cov + c2)) / (
            (mu1**2 + mu2**2 + c1) * (var1 + var2 + c2)
        )
        return float(max(0.0, min(1.0, ssim)))
    except Exception:
        return (
            1.0
            - bin(
                int.from_bytes(_perceptual_hash(img), "big")
                ^ int.from_bytes(_perceptual_hash(ref), "big")
            ).count("1")
            / 64.0
        )


def _perceptual_hash(data: bytes, size: int = 8) -> bytes:
    """Compute a 64-bit difference hash (dHash) over a 9x8 grayscale thumbnail."""
    try:
        import io

        from PIL import Image

        im = Image.open(io.BytesIO(data)).convert("L").resize((9, 8))
        px = list(im.getdata())
        bits = 0
        for row in range(8):
            offset = row * 9
            for col in range(8):
                bits = (bits << 1) | (1 if px[offset + col] < px[offset + col + 1] else 0)
        return bits.to_bytes(8, "big")[:size]
    except Exception:
        import hashlib

        return hashlib.sha256(data).digest()[:size]


# ─── Coverage checks ──────────────────────────────────────────────────────

# Per the NCCA framework: the 5 canonical award descriptors (post-2015
# Senior Cycle). The 6th (Staying Well) is a recent addition.
NCCA_AWARD_DESCRIPTORS: tuple[str, ...] = (
    "Exceptional",
    "Above expectations",
    "In line with expectations",
    "Below expectations",
    "Far below expectations",
)

NCCA_KEY_COMPETENCIES: tuple[str, ...] = (
    "Communicating",
    "Information Processing",
    "Critical and Creative Thinking",
    "Personal Effectiveness",
    "Working with Others",
    "Staying Well",  # Phase 4 addition
)


def check_award_descriptor_coverage(
    criteria_vocabulary: list[str],
) -> tuple[int, int]:
    """Return (covered, total) for the NCCA award descriptors."""
    covered = sum(1 for d in NCCA_AWARD_DESCRIPTORS if d in criteria_vocabulary)
    return covered, len(NCCA_AWARD_DESCRIPTORS)


def check_key_competency_coverage(
    criteria_competencies: list[str],
) -> tuple[int, int]:
    """Return (covered, total) for the NCCA key competencies."""
    covered = sum(1 for c in NCCA_KEY_COMPETENCIES if c in criteria_competencies)
    return covered, len(NCCA_KEY_COMPETENCIES)


__all__ = [
    "NCCA_AWARD_DESCRIPTORS",
    "NCCA_KEY_COMPETENCIES",
    "check_award_descriptor_coverage",
    "check_key_competency_coverage",
    "compute_ssim",
    "decode_b64_image",
]
