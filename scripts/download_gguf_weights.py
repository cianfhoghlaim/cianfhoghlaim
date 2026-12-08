#!/usr/bin/env python3
"""Download the canonical Gemma 4 & specialist GGUF model files for Unsloth Studio / llama-swap.

Downloads the active GGUF model files + multimodal `--mmproj` projectors from
HuggingFace Hub via the `hf` CLI into `stedding/huggingface/gguf/`.

Priority order:
  1. gemma-4-26B-A4B (`unsloth/gemma-4-26B-A4B-it-GGUF`, M4 Max primary workhorse)
  2. gemma-4-E4B     (`unsloth/gemma-4-E4B-it-GGUF`, fast light fallback)
  3. gemma-4-12B     (`unsloth/gemma-4-12B-it-GGUF`, mid-tier unified VLM)
  4. gemma-4-E2B     (`unsloth/gemma-4-E2B-it-GGUF`, compact edge VLM)
  5. paddleocr-vl-1.6 (`PaddlePaddle/PaddleOCR-VL-1.6-GGUF`, OCR specialist)

Usage:
    uv run python scripts/download_gguf_weights.py
    uv run python scripts/download_gguf_weights.py --dry-run
    uv run python scripts/download_gguf_weights.py --model gemma-4-26B-A4B
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEST_DIR = REPO_ROOT / "stedding" / "huggingface" / "gguf"
CONFIG_FILE = REPO_ROOT / "meaisinfhoghlaim" / "models" / "llama_swap_config.yaml"

MODEL_SPECS: dict[str, tuple[str, list[str]]] = {
    "gemma-4-26B-A4B": (
        "unsloth/gemma-4-26B-A4B-it-GGUF",
        ["*UD-Q4_K_XL*", "*Q4_K_M*", "*mmproj*"],
    ),
    "gemma-4-E4B": (
        "unsloth/gemma-4-E4B-it-GGUF",
        ["*UD-Q4_K_XL*", "*Q4_K_M*", "*mmproj*"],
    ),
    "gemma-4-12B": (
        "unsloth/gemma-4-12B-it-GGUF",
        ["*UD-Q4_K_XL*", "*Q4_K_M*", "*mmproj*"],
    ),
    "gemma-4-E2B": (
        "unsloth/gemma-4-E2B-it-GGUF",
        ["*UD-Q4_K_XL*", "*Q4_K_M*", "*mmproj*"],
    ),
    "paddleocr-vl-1.6": (
        "PaddlePaddle/PaddleOCR-VL-1.6-GGUF",
        ["*Q4_K_M*", "*q4_k_m*", "*mmproj*"],
    ),
}

DEFAULT_MODELS: list[str] = list(MODEL_SPECS.keys())


def check_hf_cli() -> str | None:
    """Return `hf` or `huggingface-cli` executable if available."""
    return shutil.which("hf") or shutil.which("huggingface-cli")


def download_model(model_id: str, dry_run: bool = False) -> bool:
    """Download GGUF + mmproj files for `model_id`."""
    hf_repo, patterns = MODEL_SPECS.get(
        model_id,
        (f"unsloth/{model_id}-it-GGUF", ["*UD-Q4_K_XL*", "*Q4_K_M*", "*mmproj*"]),
    )
    dest_path = DEST_DIR / model_id
    dest_path.mkdir(parents=True, exist_ok=True)

    if dry_run:
        print(f"  DRY-RUN: would download {hf_repo} ({', '.join(patterns)}) -> {dest_path}")
        return True

    cli = check_hf_cli()
    if not cli:
        return False

    print(f"  Downloading {hf_repo} -> {dest_path} ...")
    cmd = [cli, "download", hf_repo, "--local-dir", str(dest_path)]
    for pat in patterns:
        cmd.extend(["--include", pat])
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"  OK: {result.stdout.strip().splitlines()[-1] if result.stdout else 'downloaded'}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"  FAIL: {e.stderr.strip()[:200]}", file=sys.stderr)
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print what would be downloaded without actually downloading",
    )
    parser.add_argument(
        "--model",
        action="append",
        help=f"restrict to specific model IDs (default: {DEFAULT_MODELS})",
    )
    args = parser.parse_args()

    models = args.model if args.model else DEFAULT_MODELS
    print(f"Plan: download {len(models)} Gemma 4 / OCR GGUF model(s) into {DEST_DIR}")
    print()

    if not args.dry_run and not check_hf_cli():
        print("ERROR: `hf` / `huggingface-cli` not found. Install with:", file=sys.stderr)
        print("  uv tool install 'huggingface_hub[cli]'", file=sys.stderr)
        return 2

    successes = 0
    failures: list[str] = []
    for i, model_id in enumerate(models, start=1):
        print(f"[{i}/{len(models)}] {model_id}")
        if download_model(model_id, dry_run=args.dry_run):
            successes += 1
        else:
            failures.append(model_id)

    print()
    print(f"Summary: {successes} succeeded, {len(failures)} failed")
    if failures:
        print(f"  Failed: {failures}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
