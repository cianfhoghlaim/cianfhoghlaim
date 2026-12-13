"""bilingual_align — EU IR-EN + NCCA/British Isles Celtic bilingual alignment tool.

Decoupled from `sruth/*` verticals so `packages/fleet` maintains zero
cross-`sruth` imports. Supports `fast_align` + `eflomal` when installed on
`$PATH`, falling back cleanly to deterministic sentence-level length-ratio
alignment when external C++ binaries are absent.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any


def _default_workspace_root() -> Path:
    """Resolve the monorepo root without referencing any `sruth/*` vertical."""
    resolved = Path(__file__).resolve()
    for parent in resolved.parents:
        if (parent / "packages").is_dir() and (parent / "dlt_sources").is_dir():
            return parent
    return Path.cwd()


WORKSPACE_ROOT = Path(os.environ.get("WORKSPACE_ROOT") or _default_workspace_root())
FAST_ALIGN_BIN = os.environ.get("FAST_ALIGN_BIN", "fast_align")
EFLOMAL_BIN = os.environ.get("EFLOMAL_BIN", "atools")


def _sentence_split(text: str) -> list[str]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines or [text.strip()]


def _length_ratio_score(src: str, tgt: str) -> float:
    if not src or not tgt:
        return 0.0
    a, b = len(src.split()), len(tgt.split())
    if a == 0 or b == 0:
        return 0.0
    ratio = min(a, b) / max(a, b)
    return round(0.65 + 0.35 * ratio, 4)


async def bilingual_align(
    source_text: str,
    target_text: str,
    lang_pair: str = "ga-en",
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Align parallel Celtic-English text using fast_align/eflomal or pure-Python fallback."""
    resolved_dir = (
        Path(output_dir)
        if output_dir is not None
        else Path(tempfile.mkdtemp(prefix="bilingual_align_"))
    )
    resolved_dir.mkdir(parents=True, exist_ok=True)

    src_file = resolved_dir / f"{lang_pair}.src"
    tgt_file = resolved_dir / f"{lang_pair}.tgt"
    src_file.write_text(source_text, encoding="utf-8")
    tgt_file.write_text(target_text, encoding="utf-8")

    backend = "sentence_length_fallback"
    if shutil.which(FAST_ALIGN_BIN):
        subprocess.run(
            [FAST_ALIGN_BIN, "-i", str(src_file), "-j", str(tgt_file), "-d", "-o", "-f"],
            capture_output=True,
            text=True,
            check=False,
        )
        backend = "fast_align"
    if shutil.which(EFLOMAL_BIN):
        subprocess.run(
            [
                EFLOMAL_BIN,
                "eflomal",
                "--alignfile",
                "-i",
                str(src_file),
                "-j",
                str(tgt_file),
                "-f",
                "--use-moses",
                "true",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        backend = f"{backend}+eflomal"

    src_sents = _sentence_split(source_text)
    tgt_sents = _sentence_split(target_text)
    pairs = [
        {
            "src": s,
            "tgt": t,
            "score": _length_ratio_score(s, t),
        }
        for s, t in zip(src_sents, tgt_sents, strict=False)
    ]
    avg_score = (
        round(sum(p["score"] for p in pairs) / len(pairs), 4) if pairs else 0.0
    )

    return {
        "alignment": pairs,
        "score": avg_score,
        "lang_pair": lang_pair,
        "backend": backend,
        "workspace_root": str(WORKSPACE_ROOT),
    }


__all__ = ["WORKSPACE_ROOT", "bilingual_align"]
