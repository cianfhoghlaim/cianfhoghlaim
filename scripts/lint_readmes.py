#!/usr/bin/env python3
"""Validate core repository README.md coverage and relative markdown link integrity.

Checks:
1. Every required core directory contains a non-empty README.md.
2. Relative markdown file/image links in all audited README.md files resolve to
   existing files or directories on disk AND are tracked by Git (`git ls-files`),
   preventing local-only paths from 404ing on GitHub.
3. Self-referential `https://github.com/cianfhoghlaim/cianfhoghlaim/(blob|raw|tree)/main/<path>`
   links resolve to existing, Git-tracked files or directories.
   (Ignores other http/https/mailto/tel/file:///# anchors and fenced code blocks.)
"""

from __future__ import annotations

import re
import subprocess
import sys
import urllib.parse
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
    "web/hono-api/README.md",
    "bonneagar/README.md",
    "bonneagar/stacks/README.md",
    "bonneagar/iac/README.md",
    "bonneagar/komodo/README.md",
    "meaisinfhoghlaim/README.md",
    "schemas_src/README.md",
    "packages/README.md",
    "packages/structured-output/README.md",
    "dlt_sources/README.md",
    "orchestration/README.md",
    "cocoindex_flows/README.md",
    "agents/README.md",
    "notebooks/README.md",
    "notebooks/jupyter/README.md",
    "notebooks/colab/README.md",
    "sruth/crypteolas/README.md",
    "sruth/tuatha/README.md",
    "sruth/gemini_hackathon/README.md",
]

GITHUB_SELF_RE = re.compile(
    r"^https://github\.com/cianfhoghlaim/cianfhoghlaim/(?:blob|raw|tree)/main/(.*)$"
)
# Supports up to one level of balanced parentheses inside link targets (e.g. `file (1).md`).
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^()\s]*(?:\([^()]*\)[^()\s]*)*)(?:\s+[\"'][^\"']*[\"'])?\)")


def load_git_tracked_paths() -> tuple[set[str], set[str]]:
    """Load all Git-tracked file paths and their ancestor directories once."""
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=REPO_ROOT,
        capture_output=True,
        check=True,
    )
    tracked_files: set[str] = set()
    tracked_dirs: set[str] = {"."}
    for raw in result.stdout.split(b"\0"):
        if not raw:
            continue
        rel_posix = raw.decode("utf-8", errors="surrogateescape")
        tracked_files.add(rel_posix)
        parent = Path(rel_posix).parent
        while str(parent) not in ("", "."):
            p_posix = parent.as_posix()
            if p_posix in tracked_dirs:
                break
            tracked_dirs.add(p_posix)
            parent = parent.parent
    return tracked_files, tracked_dirs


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


def _extract_target(raw_target: str) -> str:
    target = raw_target.strip()
    if target.startswith("<") and target.endswith(">"):
        return target[1:-1].strip()
    return target.split()[0].strip("<>")


def check_links(
    readme_path: Path,
    tracked_files: set[str],
    tracked_dirs: set[str],
) -> list[str]:
    errors: list[str] = []
    rel = readme_path.relative_to(REPO_ROOT)
    body = strip_code_fences(readme_path.read_text(encoding="utf-8"))
    for match in LINK_RE.finditer(body):
        raw_target = match.group(1).strip()
        if not raw_target:
            continue
        target = _extract_target(raw_target)
        if not target:
            continue

        gh_match = GITHUB_SELF_RE.match(target)
        if gh_match:
            gh_rel = urllib.parse.unquote(
                gh_match.group(1).split("#", 1)[0].split("?", 1)[0]
            ).strip("/")
            if not gh_rel:
                continue
            resolved = (REPO_ROOT / gh_rel).resolve()
            if not resolved.exists():
                errors.append(
                    f"{rel}: broken GitHub self-link '{target}' -> {resolved}"
                )
            elif gh_rel not in tracked_files and gh_rel not in tracked_dirs:
                errors.append(
                    f"{rel}: untracked GitHub self-link '{target}' (not in git ls-files)"
                )
            continue

        if target.startswith(("http://", "https://", "mailto:", "tel:", "#", "file://")):
            continue
        # Remove anchor/query suffix and URL-unquote `%20` / percent-encoded UTF-8 (GitHub Markdown convention)
        clean_target = urllib.parse.unquote(target.split("#", 1)[0].split("?", 1)[0])
        if not clean_target:
            continue
        resolved = (readme_path.parent / clean_target).resolve()
        if not resolved.exists():
            errors.append(f"{rel}: broken relative link '{target}' -> {resolved}")
            continue
        try:
            resolved_rel = resolved.relative_to(REPO_ROOT).as_posix()
        except ValueError:
            # Points outside the repo (handled separately or ignored if non-repo path)
            continue
        if (
            resolved_rel != "."
            and resolved_rel not in tracked_files
            and resolved_rel not in tracked_dirs
        ):
            errors.append(
                f"{rel}: untracked relative link '{target}' -> {resolved_rel} (not in git ls-files)"
            )
    return errors


def main() -> int:
    errors: list[str] = []
    tracked_files, tracked_dirs = load_git_tracked_paths()

    for d in REQUIRED_README_DIRS:
        p = (REPO_ROOT / d / "README.md").resolve()
        if not p.is_file() or p.stat().st_size == 0:
            errors.append(f"Missing or empty required README: {d}/README.md")

    checked_links = 0
    for rel_readme in LINK_AUDITED_READMES:
        p = REPO_ROOT / rel_readme
        if p.is_file():
            checked_links += 1
            errors.extend(check_links(p, tracked_files, tracked_dirs))

    if errors:
        print("FAIL: README lint violations detected:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"OK: {len(REQUIRED_README_DIRS)} required READMEs present; "
        f"{checked_links} audited READMEs have 0 broken/untracked relative or GitHub self-links."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
