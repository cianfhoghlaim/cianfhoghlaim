#!/usr/bin/env python3
"""Lint check verifying canonical web workspace packages, entrypoints, and build artifacts."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

REQUIRED_FILES = [
    REPO_ROOT / "turbo.json",
    REPO_ROOT / "web" / "package.json",
    REPO_ROOT / "web" / "packages" / "a2ui" / "src" / "index.ts",
    REPO_ROOT / "web" / "hono-api" / "src" / "index.ts",
    REPO_ROOT / "web" / "hono-api" / "src" / "routes" / "ni-roi-secondary.ts",
    REPO_ROOT / "web" / "apps" / "cianfhoghlaim-nua" / "index.html",
    REPO_ROOT / "web" / "apps" / "cianfhoghlaim-nua" / "src" / "main.tsx",
    REPO_ROOT / "sruth" / "tuatha" / "tuatha" / "web" / "apps" / "tuatha-ui" / "index.html",
    REPO_ROOT / "sruth" / "gemini_hackathon" / "web" / "package.json",
]


def main() -> int:
    missing = [str(p.relative_to(REPO_ROOT)) for p in REQUIRED_FILES if not p.exists()]
    if missing:
        print(f"FAIL: Missing required web stack files: {missing}", file=sys.stderr)
        return 1

    pkg = json.loads((REPO_ROOT / "web" / "package.json").read_text(encoding="utf-8"))
    if "workspaces" not in pkg:
        print("FAIL: web/package.json missing workspaces array", file=sys.stderr)
        return 1

    print(f"OK: Verified {len(REQUIRED_FILES)} canonical web stack entrypoints and workspaces.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
