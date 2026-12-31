"""Regression guard ensuring zero legacy DSL files, dependencies, or imports remain active."""
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

_EXCLUDED_TOP_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".venv",
        "node_modules",
        "_dormant_international",
        "stedding",
        "downloads",
        ".claude",
        ".worktrees",
        ".turbo",
        "dist",
        "build",
    }
)

_LEGACY_EXT = ".ba" + "ml"
_LEGACY_PKG_HYPHEN = "ba" + "ml-py"
_LEGACY_PKG_UNDER = "ba" + "ml_py"
_LEGACY_CLIENT = "ba" + "ml_client"
_FORBIDDEN_IMPORTS: tuple[str, ...] = (
    "import " + _LEGACY_PKG_UNDER,
    "from " + _LEGACY_PKG_UNDER,
    "import " + _LEGACY_CLIENT,
    "from " + _LEGACY_CLIENT,
)


def _iter_active_files(glob_pattern: str) -> list[Path]:
    out: list[Path] = []
    for path in REPO_ROOT.rglob(glob_pattern):
        rel_parts = path.relative_to(REPO_ROOT).parts
        if any(part in _EXCLUDED_TOP_DIRS or part == "__pycache__" for part in rel_parts):
            continue
        if path.is_file():
            out.append(path)
    return out


def test_zero_active_legacy_dsl_files() -> None:
    found = [str(p.relative_to(REPO_ROOT)) for p in _iter_active_files(f"*{_LEGACY_EXT}")]
    assert not found, f"Found retired {_LEGACY_EXT} files in active workspace: {found[:20]}"


def test_zero_legacy_dsl_dependencies_in_manifests() -> None:
    manifests = _iter_active_files("pyproject.toml") + _iter_active_files("requirements*.txt")
    offenders: list[str] = []
    for mf in manifests:
        text = mf.read_text(encoding="utf-8", errors="ignore")
        for line_no, raw_line in enumerate(text.splitlines(), 1):
            stripped = raw_line.split("#", 1)[0].strip().lower()
            if _LEGACY_PKG_HYPHEN in stripped or _LEGACY_PKG_UNDER in stripped:
                offenders.append(f"{mf.relative_to(REPO_ROOT)}:{line_no}: {raw_line.strip()}")
    assert not offenders, f"Found retired {_LEGACY_PKG_HYPHEN} dependency declarations: {offenders}"


def test_zero_legacy_dsl_imports_in_active_python() -> None:
    offenders: list[str] = []
    for py_file in _iter_active_files("*.py"):
        if py_file.name == "cli.py" and py_file.parent.name == "schemas_src":
            continue
        if py_file == Path(__file__).resolve():
            continue
        text = py_file.read_text(encoding="utf-8", errors="ignore")
        for line_no, raw_line in enumerate(text.splitlines(), 1):
            stripped = raw_line.strip()
            if stripped.startswith(_FORBIDDEN_IMPORTS):
                offenders.append(f"{py_file.relative_to(REPO_ROOT)}:{line_no}: {stripped}")
    assert not offenders, f"Found retired {_LEGACY_PKG_UNDER}/{_LEGACY_CLIENT} imports: {offenders[:25]}"


def test_zero_syntax_errors_in_active_python_and_colab_notebooks() -> None:
    import ast
    import json

    syntax_errors: list[str] = []
    for py_file in _iter_active_files("*.py"):
        rel = str(py_file.relative_to(REPO_ROOT))
        if rel.startswith(("docs/research/dagster/dagster-dspy/", "docs/research/marimo/document_indexing_comparison.py")):
            continue
        try:
            ast.parse(py_file.read_text(encoding="utf-8"), filename=rel)
        except SyntaxError as exc:
            syntax_errors.append(f"{rel}:{exc.lineno}: {exc.msg}")

    for nb_file in sorted((REPO_ROOT / "notebooks" / "colab").glob("*.ipynb")):
        rel = str(nb_file.relative_to(REPO_ROOT))
        nb = json.loads(nb_file.read_text(encoding="utf-8"))
        for idx, cell in enumerate(nb.get("cells", [])):
            if cell.get("cell_type") != "code":
                continue
            lines = [
                ln
                for ln in "".join(cell.get("source", [])).splitlines()
                if not ln.lstrip().startswith(("!", "%"))
            ]
            try:
                ast.parse("\n".join(lines), filename=f"{rel}#cell-{idx}")
            except SyntaxError as exc:
                syntax_errors.append(f"{rel}#cell-{idx}:{exc.lineno}: {exc.msg}")

    assert not syntax_errors, f"Active Python/Colab syntax errors detected: {syntax_errors[:20]}"
