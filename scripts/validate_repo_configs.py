#!/usr/bin/env python3
"""Repo-wide strict configuration, frontmatter, and sruth isolation validator.

Checks:
1. Every `.agents/skills/**/SKILL.md` frontmatter parses cleanly with strict
   `yaml.safe_load` and defines non-empty `name` and `description`.
2. Every first-party `.yaml`/`.yml`, `.toml`, and `.json` file parses cleanly
   (excluding third-party clones, build outputs, runtime caches, and Jinja/JSONC).
3. No `sruth/<A>/` Python or TypeScript file imports directly from `sruth/<B>/`.
4. No `sruth/*/mise.toml` re-declares conflicting `[tools]` versions against
   root `mise.toml`.

Exit code 0 = all checks passed; 1 = one or more violations found.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tomllib
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    "dist",
    "build",
    ".next",
    ".nuxt",
    ".output",
    ".turbo",
    ".cache",
    "target",
    ".mypy_cache",
    ".ruff_cache",
    "stedding",
    "leabharlann",
    "archive",
    ".dagster",
    "site-packages",
    ".tox",
    "htmlcov",
    ".dlt_pipelines",
    "clones",
}

SKIP_REL_PREFIXES = (
    "docs/research/clones/",
    "docs/research/ducklake/config.yaml",
    ".agents/skills/huggingface/huggingface-paper-publisher/templates/",
)

SRUTH_IMPORT_RE = re.compile(
    r"(?:from\s+sruth\.([a-zA-Z0-9_]+)|import\s+sruth\.([a-zA-Z0-9_]+)|['\"]\.\./\.\./sruth/([a-zA-Z0-9_-]+))"
)


def is_skipped_rel(rel: str) -> bool:
    return any(rel.startswith(prefix) for prefix in SKIP_REL_PREFIXES)


def validate_skill_frontmatter(errors: list[str]) -> int:
    count = 0
    skills_dir = REPO_ROOT / ".agents" / "skills"
    if not skills_dir.is_dir():
        return 0
    for path in sorted(skills_dir.rglob("SKILL.md")):
        rel = path.relative_to(REPO_ROOT).as_posix()
        count += 1
        text = path.read_text(encoding="utf-8", errors="replace")
        m = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.DOTALL)
        if not m:
            errors.append(f"[skill-frontmatter] {rel}: missing or unclosed YAML frontmatter")
            continue
        try:
            data = yaml.safe_load(m.group(1))
        except Exception as exc:
            first = str(exc).splitlines()[0]
            errors.append(f"[skill-frontmatter] {rel}: {first}")
            continue
        if not isinstance(data, dict) or not data.get("name") or not data.get("description"):
            errors.append(f"[skill-frontmatter] {rel}: frontmatter must define 'name' and 'description'")
    return count


def validate_configs(errors: list[str]) -> dict[str, int]:
    counts = {"yaml": 0, "toml": 0, "json": 0}
    for dirpath, dirnames, filenames in os.walk(REPO_ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            path = Path(dirpath) / fn
            rel = path.relative_to(REPO_ROOT).as_posix()
            if is_skipped_rel(rel):
                continue
            ext = path.suffix.lower()
            if ext in (".yaml", ".yml"):
                counts["yaml"] += 1
                try:
                    with path.open("r", encoding="utf-8", errors="replace") as fh:
                        list(yaml.safe_load_all(fh))
                except Exception as exc:
                    errors.append(f"[yaml] {rel}: {str(exc).splitlines()[0]}")
            elif ext == ".toml":
                counts["toml"] += 1
                try:
                    with path.open("rb") as fh:
                        tomllib.load(fh)
                except Exception as exc:
                    errors.append(f"[toml] {rel}: {str(exc).splitlines()[0]}")
            elif ext == ".json" and not fn.endswith(".jsonc"):
                if "tsconfig" in fn or "jsconfig" in fn or ".vscode" in rel or fn == ".eslintrc.json":
                    continue
                counts["json"] += 1
                try:
                    with path.open("r", encoding="utf-8", errors="replace") as fh:
                        json.load(fh)
                except Exception as exc:
                    errors.append(f"[json] {rel}: {str(exc).splitlines()[0]}")
    return counts


def validate_mise_tool_pins(errors: list[str]) -> int:
    root_mise = REPO_ROOT / "mise.toml"
    if not root_mise.exists():
        return 0
    with root_mise.open("rb") as fh:
        root_tools = tomllib.load(fh).get("tools", {})
    checked = 0
    for sub_mise in sorted((REPO_ROOT / "sruth").glob("*/mise.toml")):
        checked += 1
        rel = sub_mise.relative_to(REPO_ROOT).as_posix()
        with sub_mise.open("rb") as fh:
            sub_tools = tomllib.load(fh).get("tools", {})
        for tool, ver in sub_tools.items():
            if tool in root_tools and str(ver) != str(root_tools[tool]):
                errors.append(
                    f"[mise-pin-drift] {rel}: tool {tool!r}={ver!r} conflicts with root {root_tools[tool]!r}"
                )
    return checked


def validate_sruth_isolation(errors: list[str]) -> int:
    sruth_root = REPO_ROOT / "sruth"
    if not sruth_root.is_dir():
        return 0
    checked = 0
    for sruth_dir in sorted(p for p in sruth_root.iterdir() if p.is_dir() and not p.name.startswith("__")):
        own = sruth_dir.name
        for dirpath, dirnames, filenames in os.walk(sruth_dir):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fn in filenames:
                if not fn.endswith((".py", ".ts", ".tsx")):
                    continue
                path = Path(dirpath) / fn
                checked += 1
                try:
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                for line_no, line in enumerate(text.splitlines(), 1):
                    stripped = line.strip()
                    if stripped.startswith(("#", "//", "*")):
                        continue
                    for m in SRUTH_IMPORT_RE.finditer(line):
                        target = m.group(1) or m.group(2) or m.group(3)
                        if target and target != own:
                            rel = path.relative_to(REPO_ROOT).as_posix()
                            errors.append(
                                f"[sruth-isolation] {rel}:{line_no}: sruth/{own} imports sruth/{target}"
                            )
    return checked


def main() -> int:
    errors: list[str] = []
    skills = validate_skill_frontmatter(errors)
    counts = validate_configs(errors)
    mise_files = validate_mise_tool_pins(errors)
    sruth_files = validate_sruth_isolation(errors)

    print(
        f"validate_repo_configs: checked {skills} SKILL.md, "
        f"{counts['yaml']} YAML, {counts['toml']} TOML, {counts['json']} JSON, "
        f"{mise_files} sruth mise.toml, {sruth_files} sruth source files."
    )
    if errors:
        print(f"\nFAIL: {len(errors)} violation(s) found:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("OK: all repository configs, skill frontmatter, mise pins, and sruth boundaries passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
