"""ocr_qwen3_vl_8b — DEPRECATED alias delegating to `ocr_gemma4_e4b`.

Qwen3-VL-8B-Instruct was retired in favor of Unsloth Studio Gemma 4
(`gemma-4-26b-a4b` and `gemma-4-e4b`). This module delegates directly to
`ocr_gemma4_e4b` while emitting a `DeprecationWarning` for legacy callers.
"""

from __future__ import annotations

import warnings
from typing import Any

from .ocr_gemma4_e4b import ocr_gemma4_e4b


async def ocr_qwen3_vl_8b(file_path: str, languages: list[str] | None = None) -> dict[str, Any]:
    """Deprecated alias for `ocr_gemma4_e4b`."""
    warnings.warn(
        "`ocr_qwen3_vl_8b` is deprecated and routes to `ocr_gemma4_e4b` (Unsloth Studio Gemma 4 E4B).",
        DeprecationWarning,
        stacklevel=2,
    )
    return await ocr_gemma4_e4b(file_path=file_path, languages=languages)


__all__ = ["ocr_qwen3_vl_8b"]
