#!/usr/bin/env python3
"""Boundary + hygiene gate for the ciancheiltis vertical (`sruth/ciancheiltis/`).

Run via:
    uv run python sruth/ciancheiltis/scripts/doctor.py
or (inside `sruth/ciancheiltis/`):
    mise run ciancheiltis:doctor

Checks enforced:
1. Zero sibling `sruth/*` imports (`cianchosaint`, `ciandlithe`, `gemini_hackathon`, `tuatha`).
2. Tier-1-only root `cianfhoghlaim.*` imports
   (`cianfhoghlaim.{model_registry,dlt_common,structured_shared,fleet,codeolas}`).
3. Licence coherence (`BUSL-1.1` & `CIANCHEILTIS` across `LICENSE`,
   `pyproject.toml`, and `subapp_manifest.yaml`).
4. No machine-specific `/Users/<name>/` absolute paths.
5. Valid Python AST syntax across all `.py` files in `sruth/ciancheiltis/`.
"""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

EXCLUDED_PARTS = {
    "old",
    ".git",
    ".venv",
    "node_modules",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    ".py_client",
    "stedding",
    "dist",
    "build",
}

FORBIDDEN_SIBLINGS = ("cianchosaint", "ciandlithe", "gemini_hackathon", "tuatha")

ALLOWED_TIER1_PREFIXES = (
    "cianfhoghlaim.model_registry",
    "cianfhoghlaim.dlt_common",
    "cianfhoghlaim.py_shared",
    "cianfhoghlaim.fleet",
    "cianfhoghlaim.codeolas",
)

HOME_PATH_RE = re.compile(r"/Users/(?!\{)[A-Za-z0-9._-]+/")


@dataclass
class Report:
    """Accumulates failures across checks."""

    failures: list[str] = field(default_factory=list)
    checked: dict[str, int] = field(default_factory=dict)

    def fail(self, message: str) -> None:
        self.failures.append(message)

    def counted(self, check: str, n: int) -> None:
        self.checked[check] = n


def python_files() -> list[Path]:
    """Return every in-scope Python file under `sruth/ciancheiltis/`."""
    return sorted(
        p
        for p in REPO.rglob("*.py")
        if not (EXCLUDED_PARTS & set(p.relative_to(REPO).parts))
    )


def _iter_imported_modules(tree: ast.AST) -> list[tuple[int, str]]:
    imports: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name:
                    imports.append((node.lineno, alias.name))
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            imports.append((node.lineno, node.module))
    return imports


def check_no_sibling_imports(report: Report) -> None:
    """(1) Fail on any import targeting a sibling `sruth/*` vertical."""
    files = python_files()
    for path in files:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError:
            continue
        for lineno, name in _iter_imported_modules(tree):
            parts = name.split(".")
            root = parts[0]
            sibling_via_sruth = (
                root == "sruth" and len(parts) > 1 and parts[1] in FORBIDDEN_SIBLINGS
            )
            if root in FORBIDDEN_SIBLINGS or sibling_via_sruth:
                rel = path.relative_to(REPO)
                report.fail(
                    f"sibling sruth import: {rel}:{lineno} imports {name!r}"
                )
    report.counted("sibling sruth imports", len(files))


def check_tier1_root_imports(report: Report) -> None:
    """(2) Fail on any `cianfhoghlaim.*` import outside the Tier-1 allowlist."""
    files = python_files()
    for path in files:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError:
            continue
        for lineno, name in _iter_imported_modules(tree):
            root = name.split(".", 1)[0]
            if root == "cianfhoghlaim" and not name.startswith(ALLOWED_TIER1_PREFIXES):
                rel = path.relative_to(REPO)
                report.fail(
                    f"non-tier1 root import: {rel}:{lineno} imports {name!r} "
                    f"(allowed: {', '.join(ALLOWED_TIER1_PREFIXES)})"
                )
    report.counted("tier-1 root imports", len(files))


def check_licence_coherence(report: Report) -> None:
    """(3) Verify `BUSL-1.1` & `CIANCHEILTIS` coherence across manifest, pyproject, and LICENSE."""
    inspected = 0

    pyproject = REPO / "pyproject.toml"
    if not pyproject.is_file():
        report.fail("pyproject.toml is missing")
    else:
        inspected += 1
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        lic = data.get("project", {}).get("license")
        declared = lic.get("text") if isinstance(lic, dict) else lic
        if declared != "BUSL-1.1":
            report.fail(
                f"pyproject.toml declares license={lic!r}; expected {{text = 'BUSL-1.1'}}"
            )

    manifest = REPO / "subapp_manifest.yaml"
    if not manifest.is_file():
        report.fail("subapp_manifest.yaml is missing")
    else:
        inspected += 1
        manifest_text = manifest.read_text(encoding="utf-8")
        if not re.search(r"^\s*licence:\s*BUSL-1\.1\s*$", manifest_text, re.MULTILINE):
            report.fail("subapp_manifest.yaml does not declare `licence: BUSL-1.1`")

    license_file = REPO / "LICENSE"
    if not license_file.is_file():
        report.fail("LICENSE file is missing at sruth/ciancheiltis/LICENSE")
    else:
        inspected += 1
        head = license_file.read_text(encoding="utf-8", errors="replace")[:800]
        if "CIANCHEILTIS" not in head:
            report.fail("LICENSE header does not identify CIANCHEILTIS")
        if "Business Source License 1.1" not in head or "BUSL-1.1" not in head:
            report.fail("LICENSE does not declare Business Source License 1.1 (BUSL-1.1)")
        if "CIANDLITHE Edition" in head:
            report.fail("LICENSE still contains copy-pasted CIANDLITHE Edition header")

    report.counted("licence coherence", inspected)


def check_no_home_paths(report: Report) -> None:
    """(4) Fail on machine-specific `/Users/<name>/` paths."""
    files = python_files()
    extra = [p for p in (REPO / "mise.toml", REPO / "pyproject.toml") if p.is_file()]
    scan_targets = files + extra
    for path in scan_targets:
        for lineno, line in enumerate(
            path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1
        ):
            match = HOME_PATH_RE.search(line)
            if match:
                rel = path.relative_to(REPO)
                report.fail(
                    f"machine-specific path: {rel}:{lineno} contains {match.group(0)!r}"
                )
    report.counted("machine-specific paths", len(scan_targets))


def check_python_syntax(report: Report) -> None:
    """(5) Fail on any Python file in `sruth/ciancheiltis/` that fails AST parsing."""
    files = python_files()
    for path in files:
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            report.fail(f"syntax error: {path.relative_to(REPO)}:{exc.lineno} {exc.msg}")
    report.counted("python syntax", len(files))


CHECKS = (
    ("sibling sruth imports", check_no_sibling_imports),
    ("tier-1 root imports", check_tier1_root_imports),
    ("licence coherence", check_licence_coherence),
    ("machine-specific paths", check_no_home_paths),
    ("python syntax", check_python_syntax),
)


def main() -> int:
    report = Report()
    for label, check in CHECKS:
        before = len(report.failures)
        check(report)
        status = "FAIL" if len(report.failures) > before else "ok"
        count = report.checked.get(label, "")
        suffix = f"  ({count} inspected)" if count != "" else ""
        print(f"  {status:>4}  {label}{suffix}")

    if report.failures:
        print(f"\n{len(report.failures)} failure(s):\n")
        for failure in report.failures:
            print(f"  - {failure}")
        return 1

    print("\nciancheiltis:doctor — all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
