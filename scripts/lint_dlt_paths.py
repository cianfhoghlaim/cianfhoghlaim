#!/usr/bin/env python3
"""Lint DLT source layout rules (Wave 2 canonical domain structure).

Enforces:
1. All 5 retired legacy shim directories (`filesystem`, `language`, `media`,
   `apple_photos`, `crypteolas`) have been removed from `dlt_sources/`.
2. Canonical `dlt_sources/destinations/`, `raw_files/`, `lexicographic/`,
   `cultural_heritage/`, `language_models/`, `media_personal/`, and themed
   media/crypteolas sub-trees are present.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DLT_ROOT = REPO_ROOT / "dlt_sources"

RETIRED_SHIM_DIRS = (
    "filesystem",
    "language",
    "media",
    "apple_photos",
    "crypteolas",
)

REQUIRED_DIRS = (
    "destinations",
    "raw_files",
    "lexicographic",
    "cultural_heritage",
    "language_models",
    "media_personal",
    "media_comics",
    "media_games",
    "media_text",
)


def main() -> int:
    errors: list[str] = []

    for shim in RETIRED_SHIM_DIRS:
        shim_dir = DLT_ROOT / shim
        if shim_dir.exists():
            errors.append(
                f"Retired shim directory must not exist: dlt_sources/{shim}/"
            )

    for subdir in REQUIRED_DIRS:
        target = DLT_ROOT / subdir
        if not target.is_dir():
            errors.append(f"Missing canonical DLT directory: dlt_sources/{subdir}/")

    if errors:
        print("lint:dlt-paths FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  * {err}", file=sys.stderr)
        return 1

    print(
        f"OK: all {len(RETIRED_SHIM_DIRS)} legacy shims retired and all "
        f"{len(REQUIRED_DIRS)} canonical DLT sub-trees present."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
