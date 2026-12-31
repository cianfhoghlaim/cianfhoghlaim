#!/usr/bin/env python3
"""Validate core repository README.md coverage and relative markdown link integrity.

Checks:
1. Every required core directory contains a non-empty README.md.
2. Relative markdown file links in all audited README.md files resolve to existing
   files or directories on disk (ignoring http/https/mailto/tel/# anchors and
   links inside fenced code blocks).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_README_DIRS = [
    ".",
    "agents",
    "schemas_src",
    "packages/structured-output",
    "bonneagar",
    "cocoindex_flows",
    "dlt_sources",
    "docs",
    "docs/examples",
    "meaisinfhoghlaim",
    "notebooks",
    "openspec",
    "orchestration",
    "packages",
    "scripts",
    "scripts/verify",
    "sruth",
    "tests",
    "web",
    "web/apps/cianfhoghlaim-nua",
    "web/hono-api",
]

# Audited for strict relative link integrity (new + modernized READMEs)
LINK_AUDITED_READMES = [
    "README.md",
    "docs/README.md",
    "docs/ONBOARDING-AND-CHEATSHEET.md",
    "docs/MONOREPO-AND-SRUTH.md",
    "docs/ANTIGRAVITY-AND-ECOSYSTEM.md",
    "docs/MODELS-SCHEMAS-AND-OCR.md",
    "docs/DATA-LAKEHOUSE-AND-PIPELINES.md",
    "docs/CURRICULUM-AND-BIEP.md",
    "docs/INFRASTRUCTURE-AND-DEPLOYMENT.md",
    "docs/SECURITY-SECRETS-AND-EDGE.md",
    "docs/OBSERVABILITY.md",
    "docs/DESIGN-AND-THESES.md",
    "docs/HISTORY-AND-AUDITS.md",
    "docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md",
    "sruth/ciancheiltis/README.md",
    "sruth/ciandlithe/README.md",
    "sruth/cianchosaint/README.md",
    "sruth/cianchosaint/docs/GEMINI-APPLE-SOVEREIGN-DEFENCE-JUSTIFICATION.md",
    "docs/assets/README.md",
    "docs/examples/README.md",
    "docs/research/README.md",
    "docs/stacks/README.md",
    "openspec/README.md",
    "scripts/README.md",
    "scripts/verify/README.md",
    "sruth/README.md",
    "tests/README.md",
    "web/README.md",
    "web/apps/cianfhoghlaim-nua/README.md",
]

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def strip_code_fences(text: str) -> str:
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append(line)
    return "\n".join(out)


def check_links(readme_path: Path) -> list[str]:
    errors: list[str] = []
    body = strip_code_fences(readme_path.read_text(encoding="utf-8"))
    for match in LINK_RE.finditer(body):
        raw_target = match.group(1).strip()
        if not raw_target:
            continue
        # Strip optional title: (path "title")
        target = raw_target.split()[0].strip("<>")
        if target.startswith(("http://", "https://", "mailto:", "tel:", "#", "file://")):
            continue
        # Remove anchor/query suffix
        clean_target = target.split("#", 1)[0].split("?", 1)[0]
        if not clean_target:
            continue
        resolved = (readme_path.parent / clean_target).resolve()
        if not resolved.exists():
            rel = readme_path.relative_to(REPO_ROOT)
            errors.append(f"{rel}: broken relative link '{target}' -> {resolved}")
    return errors


def main() -> int:
    errors: list[str] = []

    for d in REQUIRED_README_DIRS:
        p = (REPO_ROOT / d / "README.md").resolve()
        if not p.is_file() or p.stat().st_size == 0:
            errors.append(f"Missing or empty required README: {d}/README.md")

    checked_links = 0
    for rel_readme in LINK_AUDITED_READMES:
        p = REPO_ROOT / rel_readme
        if p.is_file():
            checked_links += 1
            errors.extend(check_links(p))

    if errors:
        print("FAIL: README lint violations detected:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"OK: {len(REQUIRED_README_DIRS)} required READMEs present; "
        f"{checked_links} audited READMEs have 0 broken relative links."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
