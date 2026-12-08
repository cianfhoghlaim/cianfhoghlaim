"""Download active Unsloth Gemma 4 GGUFs to stedding/huggingface/gguf/.

Populates the local GGUF cache (`UD-Q4_K_XL`, `Q4_K_M`, and `mmproj` vision
projectors) for native macOS Unsloth Studio (`unsloth studio -p 8888`) and
`llama-swap`. Tombstoned (`available=False`) legacy models are skipped.

Usage:
    uv run python scripts/download_unsloth_models.py            # download active models
    uv run python scripts/download_unsloth_models.py --dry-run  # list only
    uv run python scripts/download_unsloth_models.py --key gemma-4-26B-A4B
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import warnings
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

warnings.filterwarnings("ignore")

from meaisinfhoghlaim.models.registry import VISION_MODELS  # noqa: E402

DEFAULT_CACHE_DIR = Path(
    os.environ.get(
        "LLAMA_SWAP_CACHE_DIR",
        str(_REPO_ROOT / "stedding" / "huggingface" / "gguf"),
    )
)


def download_model(model_id: str, cache_dir: Path, dry_run: bool = False) -> bool:
    """Download a single Unsloth GGUF (`UD-Q4_K_XL` / `Q4_K_M` + `mmproj`)."""
    if dry_run:
        print(f"  [DRY-RUN] would download: {model_id} (UD-Q4_K_XL / Q4_K_M + mmproj)")
        return True

    target = cache_dir / model_id.split("/")[-1]
    target.mkdir(parents=True, exist_ok=True)

    patterns = [
        "*UD-Q4_K_XL*",
        "*Q4_K_M*",
        "*q4_k_m*",
        "*mmproj*",
    ]
    env = os.environ.copy()
    env.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "600")

    for pattern in patterns:
        cmd = [
            "huggingface-cli",
            "download",
            model_id,
            "--local-dir",
            str(target),
            "--include",
            pattern,
        ]
        print(f"  $ {' '.join(cmd)}")
        try:
            subprocess.run(cmd, check=True, env=env, capture_output=True, text=True)
        except subprocess.CalledProcessError:
            print(f"  NOTE: pattern '{pattern}' not matched in {model_id}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=DEFAULT_CACHE_DIR,
        help=f"Cache directory (default: {DEFAULT_CACHE_DIR})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List the models that would be downloaded without actually downloading",
    )
    parser.add_argument(
        "--key",
        help="Only download this specific registry key (default: all active Unsloth GGUFs)",
    )
    args = parser.parse_args()

    print(f"Downloading active Unsloth GGUFs to {args.cache_dir}")
    if args.dry_run:
        print("(DRY-RUN mode)")
    print()

    n_total = 0
    n_ok = 0
    n_skip = 0
    for key, model in VISION_MODELS.items():
        if args.key and key != args.key:
            continue
        if not model.available:
            n_skip += 1
            continue
        if not model.unsloth_id:
            print(f"  [SKIP] {key} (no Unsloth GGUF variant)")
            n_skip += 1
            continue
        n_total += 1
        print(f"[{n_total}] {key} -> {model.unsloth_id}")
        if download_model(model.unsloth_id, args.cache_dir, args.dry_run):
            n_ok += 1
        print()

    print(f"Summary: {n_ok}/{n_total} active Unsloth GGUFs processed, {n_skip} skipped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
