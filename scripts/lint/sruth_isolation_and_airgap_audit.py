#!/usr/bin/env python3
"""Fast AST linter for sruth/* isolation boundaries & Zone-B zero-egress air-gap law.

Enforces GEMINI.md §1 invariants:
  1. Code inside sruth/<flow_A>/ MUST NOT import directly from sruth/<flow_B>/ (A != B).
  2. Active Python files must not import retired `baml_client` or `pydantic_ai` harnesses.
  3. Zone-B air-gap modules (sruth/ciandlithe/**, sruth/cianchosaint/**/intranet*) must
     not hardcode external cloud telemetry/LLM endpoints without explicit guard checks.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRUTH_ROOT = REPO_ROOT / "sruth"
FORBIDDEN_IMPORTS = {"pydantic_ai", "baml_client"}
ZONE_B_CLOUD_ENDPOINTS = (
    "https://api.openai.com",
    "https://api.anthropic.com",
    "https://logfire-api.pydantic.dev",
)


def _check_file(path: Path) -> list[str]:
    issues: list[str] = []
    rel = path.relative_to(REPO_ROOT)
    parts = rel.parts
    own_sruth = parts[1] if len(parts) > 2 and parts[0] == "sruth" else None
    try:
        src = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return issues

    # Zone-B hardcoded cloud endpoint check (skip test files asserting blocklists)
    is_zone_b = (
        own_sruth == "ciandlithe"
        or (own_sruth == "cianchosaint" and "intranet" in str(rel).lower())
    )
    if is_zone_b and "tests" not in parts and "ZERO_EGRESS" not in src:
        for ep in ZONE_B_CLOUD_ENDPOINTS:
            if ep in src:
                issues.append(f"{rel}: Zone-B module references cloud endpoint {ep} without ZERO_EGRESS guard")

    try:
        tree = ast.parse(src, filename=str(rel))
    except SyntaxError:
        return issues

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            top = node.module.split(".", 1)[0]
            if top in FORBIDDEN_IMPORTS:
                issues.append(f"{rel}:{node.lineno}: forbidden retired import '{node.module}'")
            if own_sruth and node.module.startswith("sruth."):
                segs = node.module.split(".")
                if len(segs) >= 2 and segs[1] != own_sruth:
                    issues.append(
                        f"{rel}:{node.lineno}: cross-sruth import forbidden ({own_sruth} -> sruth.{segs[1]})"
                    )
        elif isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".", 1)[0]
                if top in FORBIDDEN_IMPORTS:
                    issues.append(f"{rel}:{node.lineno}: forbidden retired import '{alias.name}'")
                if own_sruth and alias.name.startswith("sruth."):
                    segs = alias.name.split(".")
                    if len(segs) >= 2 and segs[1] != own_sruth:
                        issues.append(
                            f"{rel}:{node.lineno}: cross-sruth import forbidden ({own_sruth} -> sruth.{segs[1]})"
                        )
    return issues


def main() -> int:
    issues: list[str] = []
    scanned = 0
    if SRUTH_ROOT.is_dir():
        for p in sorted(SRUTH_ROOT.rglob("*.py")):
            if any(skip in p.parts for skip in ("__pycache__", ".venv", "node_modules", "_archive")):
                continue
            scanned += 1
            issues.extend(_check_file(p))

    if issues:
        print(f"FAIL: {len(issues)} sruth isolation/air-gap violation(s):", file=sys.stderr)
        for i in issues:
            print(f"  - {i}", file=sys.stderr)
        return 1

    print(f"OK: {scanned} sruth/*.py file(s) passed isolation, retired-harness, and Zone-B air-gap AST audit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
