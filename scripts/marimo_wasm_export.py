#!/usr/bin/env python3
"""Marimo WASM export for BIEP v3 jurisdiction dashboards.

Per the 2026-08-05-marimo-wasm-and-cigrunners-v1 change (closes
GitHub issue #54 — Marimo WASM delta export + manifest publishing + theme).

Exports each BIEP v3 jurisdiction dashboard notebook to a WebAssembly
bundle + a JSON manifest. The bundles are published to
web/apps/cianfhoghlaim-nua/public/notebooks/ as static assets.

Usage:
    uv run python scripts/marimo_wasm_export.py
    uv run python scripts/marimo_wasm_export.py --notebooks-root notebooks/leaving_cert/03_leaving_cert
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_PEP723_IMPORT_RE = re.compile(
    r"^(?P<indent>[ \t]*)from notebooks\._shared\._pep723_template import CANONICAL_DEPENDENCIES\b(?P<comment>[^\n]*)$",
    re.MULTILINE,
)

# Compact pure-stdlib Pyodide fallback shim injected into exported WASM copies
# so standalone browser bundles never crash with `ModuleNotFoundError: No module named 'notebooks'`.
_PYODIDE_NOTEBOOKS_SHIM = """# --- Pyodide WASM fallback shim (injected by scripts/marimo_wasm_export.py) ---
try:
    import notebooks._shared  # noqa: F401
except ImportError:
    import sys as _sys
    import types as _types

    def _wasm_noop(*_args, **_kwargs):
        return None

    def _wasm_make_mod(_name, _attrs=None, _area_shim=False):
        _m = _types.ModuleType(_name)
        _m.__path__ = []
        if _attrs:
            for _k, _v in _attrs.items():
                setattr(_m, _k, _v)
        if _area_shim:
            def _getattr(_attr):
                if _attr.endswith("_TABS"):
                    return []
                if _attr.startswith("build_"):
                    return _wasm_noop
                return _wasm_noop
            _m.__getattr__ = _getattr
        else:
            def _getattr(_attr):
                return _wasm_noop
            _m.__getattr__ = _getattr
        _sys.modules[_name] = _m
        return _m

    _nb = _wasm_make_mod("notebooks")
    _sh = _wasm_make_mod("notebooks._shared")
    _nb._shared = _sh
    _sh._pep723_template = _wasm_make_mod(
        "notebooks._shared._pep723_template",
        {"CANONICAL_DEPENDENCIES": []},
    )
    _sh.marimo_patterns = _wasm_make_mod(
        "notebooks._shared.marimo_patterns",
        {
            "setup_biep_registry_header": _wasm_noop,
            "cli_argparser_biep": _wasm_noop,
            "cli_main_if_argv": _wasm_noop,
            "cli_payload_to_output": _wasm_noop,
        },
    )
    _sh.marimo_integration_runtime = _wasm_make_mod(
        "notebooks._shared.marimo_integration_runtime"
    )
    _sh.db = _wasm_make_mod("notebooks._shared.db", {"connect_md": _wasm_noop})
    _ash = _wasm_make_mod("notebooks._shared.area_shims")
    _sh.area_shims = _ash
    for _sub in (
        "biep_v3_dashboard",
        "meaisin",
        "celtic_languages",
        "corpus_overview",
        "speedrun_mmo",
        "academic_history",
        "irish_law",
        "sync_health",
    ):
        setattr(
            _ash,
            _sub,
            _wasm_make_mod(f"notebooks._shared.area_shims.{_sub}", _area_shim=True),
        )
# --- End Pyodide WASM fallback shim ---
"""


def _insert_shim_after_header(source: str, shim: str) -> str:
    """Insert ``shim`` after shebang, encoding, leading docstring, and ``__future__`` imports."""
    lines = source.splitlines(keepends=True)
    idx = 0
    # Skip shebang / leading blank lines / comments
    while idx < len(lines) and (
        not lines[idx].strip()
        or lines[idx].lstrip().startswith("#")
    ):
        idx += 1
    # Skip leading triple-quoted module docstring if present
    if idx < len(lines):
        stripped = lines[idx].lstrip()
        for quote in ('"""', "'''"):
            if stripped.startswith(quote):
                if stripped.count(quote) >= 2 and len(stripped.strip()) > 3:
                    idx += 1
                else:
                    idx += 1
                    while idx < len(lines) and quote not in lines[idx]:
                        idx += 1
                    if idx < len(lines):
                        idx += 1
                break
    # Skip blank lines and `from __future__ import ...`
    while idx < len(lines) and (
        not lines[idx].strip()
        or lines[idx].lstrip().startswith("from __future__ import ")
    ):
        idx += 1
    prefix = "".join(lines[:idx])
    rest = "".join(lines[idx:])
    return f"{prefix}{shim}\n{rest}"


def sanitize_notebook_for_wasm(source: str) -> str:
    """Inject a Pyodide fallback shim and guard ``CANONICAL_DEPENDENCIES`` imports.

    Standalone Pyodide bundles do not include the ``notebooks`` package, so
    unguarded imports from ``notebooks._shared.*`` crash at startup with
    ``ModuleNotFoundError: No module named 'notebooks'``.
    """
    def _replace(match: re.Match[str]) -> str:
        indent = match.group("indent")
        comment = match.group("comment")
        return (
            f"{indent}try:\n"
            f"{indent}    from notebooks._shared._pep723_template import CANONICAL_DEPENDENCIES{comment}\n"
            f"{indent}except ImportError:\n"
            f"{indent}    CANONICAL_DEPENDENCIES = []"
        )

    guarded = _PEP723_IMPORT_RE.sub(_replace, source)
    if "Pyodide WASM fallback shim" not in guarded:
        guarded = _insert_shim_after_header(guarded, _PYODIDE_NOTEBOOKS_SHIM)
    return guarded

# The 16 BIEP v3 jurisdiction + grouped dashboards to export
# (per the 2026-08-10-marimo-v14-cascading-effects-verification-v1 change)
DASHBOARD_NOTEBOOKS = [
    "19_ireland_pipeline_dashboard",
    "20_england_pipeline_dashboard",
    "21_sct_wls_ni_pipeline_dashboard",
    "22_crown_dependencies_dashboard",
    "23_8_jurisdiction_overview",
    "24_deployment_control_panel",
    "26_aistear_dashboard",
    "27_primary_dashboard",
    "40_leaving_cert_subject_panel",
    "meaisin_ops_console",
    "celtic_languages",
    "corpus_overview",
    "speedrun_mmo",
    "academic_history",
    "irish_law",
    "sync_health",
]

# The canonical Cianfhoghlaim theme (CSS-only — applied at runtime via a
# <link rel="stylesheet"> tag that the marimo WASM export injects post-build).
CIANFHOGHLAIM_THEME_CSS = """
/* Cianfhoghlaim canonical theme for marimo WASM */
:root {
  --ci-primary: #1e40af;
  --ci-secondary: #059669;
  --ci-bg: #ffffff;
  --ci-text: #1f2937;
  --ci-accent: #f59e0b;
}
body {
  background: var(--ci-bg);
  color: var(--ci-text);
  font-family: -apple-system, system-ui, sans-serif;
}
h1 { color: var(--ci-primary); }
h2 { color: var(--ci-secondary); }
button { background: var(--ci-primary); color: white; }
"""


def export_notebook_to_wasm(notebook_path: Path, output_root: Path) -> dict[str, Any]:
    """Export a single .py notebook to a WASM bundle + manifest.

    Real implementation uses `marimo export wasm` (available in marimo 0.13+).
    Falls back to a placeholder index.html when `marimo` is not on PATH.
    """
    bundle_name = notebook_path.stem
    output_dir = output_root / bundle_name
    output_dir.mkdir(parents=True, exist_ok=True)

    bundle_size = 0
    used_real_export = False
    if shutil.which("marimo"):
        # Run marimo export html-wasm (the `wasm` subcommand was renamed in marimo 0.13+)
        # against a sanitized temp copy so Pyodide doesn't crash on `notebooks` imports.
        sanitized_source = sanitize_notebook_for_wasm(
            notebook_path.read_text(encoding="utf-8")
        )
        with tempfile.TemporaryDirectory(prefix="marimo_wasm_") as tmp_dir:
            sanitized_path = Path(tmp_dir) / notebook_path.name
            sanitized_path.write_text(sanitized_source, encoding="utf-8")
            result = subprocess.run(
                [
                    "marimo",
                    "export",
                    "html-wasm",
                    str(sanitized_path),
                    "--output",
                    str(output_dir / "wasm"),
                    "--mode",
                    "run",
                    "--force",
                ],
                capture_output=True,
                text=True,
            )
        if result.returncode != 0:
            print(f"WARN: marimo export failed for {notebook_path.name}: {result.stderr[:200]}")
        else:
            used_real_export = True
            wasm_dir = output_dir / "wasm"
            if wasm_dir.exists():
                bundle_size = sum(f.stat().st_size for f in wasm_dir.rglob("*"))

    if not used_real_export:
        # Placeholder: write a minimal index.html with the canonical theme
        placeholder = output_dir / "index.html"
        placeholder.write_text(
            f"<!DOCTYPE html><html><head><title>{bundle_name}</title>"
            f"<style>{CIANFHOGHLAIM_THEME_CSS}</style></head>"
            f"<body><h1>{bundle_name}</h1>"
            f"<p>This is a Marimo WASM placeholder. Run with <code>marimo</code> on "
            f"PATH to generate the real bundle. See scripts/marimo_wasm_export.py "
            f"and openspec/changes/2026-07-14-fix-foundation-v7-flattening-and-structured-drift-v1/.</p>"
            f"</body></html>"
        )
        bundle_size = placeholder.stat().st_size

    manifest = {
        "name": bundle_name,
        "path": str(notebook_path),
        "bundle_dir": str(output_dir),
        "exported_at": datetime.now(UTC).isoformat(),
        "marimo_version": "0.13+",
        "real_export": used_real_export,
        "bundle_size_kb": bundle_size / 1024,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="marimo_wasm_export",
        description="Export BIEP v3 jurisdiction dashboard notebooks to Marimo WASM bundles",
    )
    parser.add_argument(
        "--notebooks-root",
        default="notebooks",
        help="Root directory containing the BIEP v3 notebook .py files (default: notebooks — the post-v7 flat layout)",
    )
    parser.add_argument(
        "--output-root",
        default="web/apps/cianfhoghlaim-nua/public/notebooks",
        help="Root directory for the WASM bundle output (default: cianfhoghlaim-nua/public/notebooks)",
    )
    args = parser.parse_args(argv)

    repo_root = Path.cwd()
    nb_root = repo_root / args.notebooks_root
    out_root = repo_root / args.output_root
    if not nb_root.exists():
        print(f"ERROR: notebooks root not found: {nb_root}", file=sys.stderr)
        return 1
    out_root.mkdir(parents=True, exist_ok=True)

    results = []
    for name in DASHBOARD_NOTEBOOKS:
        nb_path = nb_root / f"{name}.py"
        if not nb_path.exists():
            print(f"WARN: {nb_path} not found, skipping", file=sys.stderr)
            continue
        print(f"Exporting {name}...")
        result = export_notebook_to_wasm(nb_path, out_root)
        results.append(result)
        real = "REAL" if result.get("real_export") else "PLACEHOLDER"
        print(f"  [{real}] {result['bundle_dir']}  size={result['bundle_size_kb']:.1f}KB")

    master_manifest = {
        "exported_at": datetime.now(UTC).isoformat(),
        "count": len(results),
        "real_export_count": sum(1 for r in results if r.get("real_export")),
        "placeholder_count": sum(1 for r in results if not r.get("real_export")),
        "notebooks": results,
    }
    (out_root / "manifest.json").write_text(json.dumps(master_manifest, indent=2))
    print(f"\nExported {len(results)} notebooks to {out_root}")
    print(
        f"  real={master_manifest['real_export_count']}  placeholder={master_manifest['placeholder_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
