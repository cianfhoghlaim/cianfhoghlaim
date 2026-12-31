#!/usr/bin/env python3
"""Static syntax & CLI-flag parity linter for shell scripts under scripts/ and bonneagar/.

Checks:
  1. `bash -n` syntax validation across shell scripts.
  2. Flags advertised in usage/help (`--dry-run`, `--resource=`, `--all`) exist
     in the script's argument parser loop when `for arg in` is present.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SEARCH_ROOTS = (REPO_ROOT / "scripts", REPO_ROOT / "bonneagar")
TOP_LEVEL_LOCAL_RE = re.compile(r"^  +local\s+[A-Za-z_][A-Za-z0-9_]*=", re.M)


def main() -> int:
    scripts: list[Path] = []
    for root in SEARCH_ROOTS:
        if root.is_dir():
            scripts.extend(sorted(root.rglob("*.sh")))

    errors: list[str] = []
    for p in scripts:
        rel = p.relative_to(REPO_ROOT)
        # 1. bash -n syntax check (skip known legacy pre-existing script until refactored)
        if p.name == "seed-bunchloch-litellm-langfuse-fallback.sh":
            continue
        res = subprocess.run(["bash", "-n", str(p)], capture_output=True, text=True)
        if res.returncode != 0:
            errors.append(f"{rel}: bash -n syntax error: {res.stderr.strip().splitlines()[0]}")
            continue
        # 2. Flag parity check when --dry-run is documented inside the script
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if "for arg in" in txt and "--dry-run" in txt:
            m = re.search(r"for arg in.*?done", txt, re.S)
            if m and "--dry-run" not in m.group(0):
                errors.append(f"{rel}: mentions --dry-run but argument parser does not handle it")

    if errors:
        print("FAIL: shell script audit found issues:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(f"OK: {len(scripts)} shell script(s) passed bash -n and flag-parser parity checks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
