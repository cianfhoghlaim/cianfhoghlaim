#!/usr/bin/env python3
"""Lint DLT source layout rules (Wave 1 master plan §1.10).

Enforces:
1. Deprecated `dlt_sources/language/` grab-bag contains only `__init__.py`
   (no stray `.py` source modules).
2. Canonical `dlt_sources/destinations/` package and themed media sub-trees
   (`media_comics`, `media_games`, `media_text`) are present.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DLT_ROOT = REPO_ROOT / "dlt_sources"

REQUIRED_DIRS = (
    "destinations",
    "media_comics",
    "media_games",
    "media_text",
)


def main() -> int:
    errors: list[str] = []

    language_dir = DLT_ROOT / "language"
    if language_dir.exists():
        stray_files = sorted(
            p.relative_to(REPO_ROOT)
            for p in language_dir.rglob("*.py")
            if p.name != "__init__.py" and "__pycache__" not in p.parts
        )
        if stray_files:
            errors.append(
                "Deprecated dlt_sources/language/ contains source modules "
                "(only __init__.py is allowed):\n  - "
                + "\n  - ".join(str(p) for p in stray_files)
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
        "OK: dlt_sources/language/ contains only __init__.py and canonical "
        f"sub-trees ({', '.join(REQUIRED_DIRS)}) are present."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
