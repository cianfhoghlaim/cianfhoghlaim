"""Caighdeán Oifigiúil post-processor for Gaeilge CocoIndex 1.4 flows."""

from __future__ import annotations

from typing import Any

from .._shared.caighdean_standardize import CaighdeanTransform, standardize_full_clean

_caighdean: CaighdeanTransform | None = None


def _get_caighdean() -> CaighdeanTransform:
    global _caighdean
    if _caighdean is None:
        _caighdean = CaighdeanTransform()
    return _caighdean


def standardize_gaeilge_chunk(text: str) -> tuple[str, str, int]:
    """Standardise a Gaeilge chunk via pre-clean + Caighdeán Oifigiúil.

    Returns `(standardised_text, raw_text, change_count)`.
    """
    cleaned, _audio_links = standardize_full_clean(text)
    caighdean: Any = _get_caighdean()
    standardised = str(caighdean.transform(cleaned).transformed)

    original_words = cleaned.split()
    standardised_words = standardised.split()
    change_count = sum(
        1 for orig, std in zip(original_words, standardised_words, strict=False) if orig != std
    )
    change_count += abs(len(original_words) - len(standardised_words))
    return standardised, text, change_count


__all__ = ["standardize_gaeilge_chunk"]
