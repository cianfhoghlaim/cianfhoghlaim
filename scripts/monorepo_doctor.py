#!/usr/bin/env python3
"""Monorepo-wide AST boundary & hygiene gate for cianfhoghlaim + sruth/*.

Promoted and generalized from sruth/tuatha/scripts/doctor.py.
Run via:
    uv run python scripts/monorepo_doctor.py [--strict]
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

EXCLUDED_PARTS = {
    ".git",
    ".venv",
    "node_modules",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    ".turbo",
    ".cocoindex_code",
    "baml_client",
    "baml_client_ts",
    ".baml_client",
    "stedding",
    "downloads",
    "_dormant_international",
    "docs",
    "old",
    "dist",
    "target",
}

SRUTH_VERTICALS = ("ciancheiltis", "cianchosaint", "ciandlithe", "gemini_hackathon", "tuatha")
ALLOWED_TIER1_PREFIXES = (
    "cianfhoghlaim.agui_bridge",
    "cianfhoghlaim.dlt_common",
    "cianfhoghlaim.fleet",
    "cianfhoghlaim.model_registry",
    "cianfhoghlaim.observability",
    "cianfhoghlaim.theming",
    "meaisinfhoghlaim.media_studio",
)

HOME_PATH_RE = re.compile(r"/Users/(?!\{)[A-Za-z0-9._-]+/")


@dataclass
class DoctorReport:
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checked: dict[str, int] = field(default_factory=dict)

    def fail(self, msg: str) -> None:
        self.failures.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


def _iter_python_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for p in root.rglob("*.py"):
        if EXCLUDED_PARTS & set(p.relative_to(REPO).parts):
            continue
        out.append(p)
    return out


def check_no_bak_files(report: DoctorReport) -> None:
    baks = [
        p
        for p in REPO.rglob("*.bak")
        if not (EXCLUDED_PARTS & set(p.relative_to(REPO).parts))
    ]
    for p in baks:
        report.fail(f"committed backup file: {p.relative_to(REPO)}")
    report.checked["bak files"] = len(baks)


def check_sruth_isolation(report: DoctorReport) -> None:
    inspected = 0
    for vertical in SRUTH_VERTICALS:
        vroot = REPO / "sruth" / vertical
        if not vroot.is_dir():
            continue
        forbidden_siblings = {v for v in SRUTH_VERTICALS if v != vertical}
        for path in _iter_python_files(vroot):
            inspected += 1
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            except SyntaxError as exc:
                report.fail(f"syntax error: {path.relative_to(REPO)}:{exc.lineno} {exc.msg}")
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                else:
                    continue
                for name in names:
                    if not name:
                        continue
                    root_pkg = name.split(".", 1)[0]
                    if root_pkg in forbidden_siblings:
                        report.fail(
                            f"sruth cross-import: {path.relative_to(REPO)}:{node.lineno} "
                            f"imports sibling vertical {name!r}"
                        )
                    elif root_pkg == "cianfhoghlaim" and not name.startswith(ALLOWED_TIER1_PREFIXES):
                        report.warn(
                            f"non-tier1 root import in sruth/{vertical}: "
                            f"{path.relative_to(REPO)}:{node.lineno} imports {name!r}"
                        )
    report.checked["sruth isolation"] = inspected


def check_duplicate_coco_apps(report: DoctorReport) -> None:
    coco_root = REPO / "cocoindex_flows"
    if not coco_root.is_dir():
        return
    files = _iter_python_files(coco_root)
    for path in files:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError:
            continue
        app_calls = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Attribute) and func.attr == "App":
                    app_calls += 1
        if app_calls > 1 and "_factory" not in path.parts:
            report.warn(
                f"multiple coco.App() declarations ({app_calls}) in {path.relative_to(REPO)}"
            )
    report.checked["cocoindex duplicate apps"] = len(files)


def check_licences(report: DoctorReport) -> None:
    checked = 0
    for vertical in ("tuatha", "ciancheiltis"):
        vroot = REPO / "sruth" / vertical
        pyproj = vroot / "pyproject.toml"
        if not pyproj.is_file():
            continue
        checked += 1
        data = tomllib.loads(pyproj.read_text(encoding="utf-8"))
        lic = data.get("project", {}).get("license")
        declared = lic.get("text") if isinstance(lic, dict) else lic
        for lf in vroot.glob("LICENSE*"):
            if not lf.is_file():
                continue
            head = lf.read_text(encoding="utf-8", errors="replace")[:400]
            if declared == "BUSL-1.1" and head.lstrip().startswith("MIT License"):
                report.fail(
                    f"licence mismatch in sruth/{vertical}: pyproject={declared!r} "
                    f"but {lf.name} is MIT"
                )
    report.checked["licence coherence"] = checked


def check_home_paths(report: DoctorReport) -> None:
    targets = [
        REPO / "packages",
        REPO / "observability",
        REPO / "notebooks" / "cli.py",
        REPO / "sruth" / "tuatha" / "tuatha",
    ]
    inspected = 0
    for t in targets:
        files = [t] if t.is_file() else (_iter_python_files(t) if t.is_dir() else [])
        for path in files:
            inspected += 1
            for lineno, line in enumerate(
                path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1
            ):
                m = HOME_PATH_RE.search(line)
                if m:
                    report.warn(
                        f"hardcoded home path: {path.relative_to(REPO)}:{lineno} ({m.group(0)})"
                    )
    report.checked["home paths"] = inspected


CHECKS = (
    ("bak files", check_no_bak_files),
    ("sruth isolation", check_sruth_isolation),
    ("cocoindex duplicate apps", check_duplicate_coco_apps),
    ("licence coherence", check_licences),
    ("home paths", check_home_paths),
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Monorepo AST boundary & hygiene doctor")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures")
    args = parser.parse_args(argv)

    report = DoctorReport()
    for label, fn in CHECKS:
        before_f = len(report.failures)
        before_w = len(report.warnings)
        fn(report)
        new_f = len(report.failures) - before_f
        new_w = len(report.warnings) - before_w
        status = "FAIL" if new_f else ("WARN" if new_w else "ok")
        cnt = report.checked.get(label, "")
        print(f"  {status:>4}  {label} ({cnt} inspected, {new_f} fail, {new_w} warn)")

    if report.warnings:
        print(f"\nWarnings ({len(report.warnings)}):")
        for w in report.warnings[:25]:
            print(f"  ! {w}")
        if len(report.warnings) > 25:
            print(f"  ... and {len(report.warnings) - 25} more")

    if report.failures or (args.strict and report.warnings):
        print(f"\nFailures ({len(report.failures)}):")
        for f in report.failures:
            print(f"  - {f}")
        return 1

    print("\nmonorepo_doctor — passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
