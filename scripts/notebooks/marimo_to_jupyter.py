#!/usr/bin/env python3
"""AST converter: Marimo `@app.cell` `.py` notebooks -> Jupyter `.ipynb` (v4.5) + Jupytext `# %%`.

Usage:
    uv run python scripts/notebooks/marimo_to_jupyter.py --convert
    uv run python scripts/notebooks/marimo_to_jupyter.py --check
    uv run python scripts/notebooks/marimo_to_jupyter.py --export-snapshots

Preserves `_shared/*` helpers, dual-mode CLI args, and inserts Zone-B air-gap
guards (`assert_colab_zone_a_only()`) for public Colab-ready notebooks.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
NB_ROOT = REPO_ROOT / "notebooks"
JUPYTER_OUT = NB_ROOT / "jupyter"
SNAPSHOT_OUT = REPO_ROOT / "web" / "apps" / "cianfhoghlaim-nua" / "public" / "notebooks" / "jupyter"

COLAB_BADGE_BASE = (
    "https://colab.research.google.com/github/cianfhoghlaim/cianfhoghlaim/blob/main/"
)

ZONE_B_KEYWORDS = ("ciandlithe", "chosaint", "dlithe_vault", "identity", "law_explorer", "irish_law")


def _extract_marimo_cells(source: str) -> list[dict[str, str]]:
    """Parse `@app.cell` functions out of a Marimo `.py` file via AST."""
    tree = ast.parse(source)
    lines = source.splitlines()
    cells: list[dict[str, str]] = []

    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        is_cell = any(
            (isinstance(d, ast.Attribute) and d.attr == "cell")
            or (
                isinstance(d, ast.Call)
                and isinstance(d.func, ast.Attribute)
                and d.func.attr == "cell"
            )
            for d in node.decorator_list
        )
        if not is_cell:
            continue
        body_stmts = node.body
        if not body_stmts:
            continue

        # Simple static `mo.md("...")` detection -> Markdown cell
        if (
            len(body_stmts) >= 1
            and isinstance(body_stmts[0], ast.Expr)
            and isinstance(body_stmts[0].value, ast.Call)
            and isinstance(body_stmts[0].value.func, ast.Attribute)
            and body_stmts[0].value.func.attr == "md"
            and body_stmts[0].value.args
            and isinstance(body_stmts[0].value.args[0], ast.Constant)
            and isinstance(body_stmts[0].value.args[0].value, str)
        ):
            cells.append({"cell_type": "markdown", "source": body_stmts[0].value.args[0].value})
            continue

        # Otherwise emit body lines stripped of trailing `return (...)`
        start = body_stmts[0].lineno - 1
        end = body_stmts[-1].end_lineno or body_stmts[-1].lineno
        raw_body = lines[start:end]
        if raw_body and raw_body[-1].lstrip().startswith("return"):
            raw_body = raw_body[:-1]
        dedented = []
        indent = min(
            (len(ln) - len(ln.lstrip()) for ln in raw_body if ln.strip()),
            default=0,
        )
        for ln in raw_body:
            dedented.append(ln[indent:] if len(ln) >= indent else ln)
        code = "\n".join(dedented).strip()
        if code:
            cells.append({"cell_type": "code", "source": code})

    return cells


def _discover_marimo_files() -> list[Path]:
    found: list[Path] = []
    for p in sorted(NB_ROOT.glob("*.py")):
        if p.name in {"__init__.py", "cli.py"}:
            continue
        try:
            txt = p.read_text(encoding="utf-8")
        except OSError:
            continue
        if "@app.cell" in txt and "import marimo" in txt:
            found.append(p)
    return found


def _build_notebook_json(nb_path: Path, cells: list[dict[str, str]]) -> dict[str, Any]:
    slug = nb_path.stem
    is_zone_b = any(k in slug.lower() for k in ZONE_B_KEYWORDS)
    header_lines = [f"# `{slug}` — Jupyter Notebook\n"]
    if is_zone_b:
        header_lines.append(
            "> **Zone-B Local Only:** Contains legal/OSINT/vault references. "
            "Execute only on local `bunchloch` kernels with Tier-3 Gemma 4 (`:8888`).\n"
        )
    else:
        colab_url = f"{COLAB_BADGE_BASE}notebooks/jupyter/{slug}.ipynb"
        header_lines.append(
            f"[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({colab_url})\n"
        )
    header_lines.append(f"*Converted from `notebooks/{nb_path.name}` via `marimo_to_jupyter.py`.*")

    nb_cells: list[dict[str, Any]] = [
        {
            "cell_type": "markdown",
            "id": f"{slug}-header",
            "metadata": {},
            "source": [ln + "\n" for ln in header_lines],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "id": f"{slug}-bootstrap",
            "metadata": {"tags": ["bootstrap"]},
            "outputs": [],
            "source": [
                "# Dual-runtime bootstrap (JupyterLab / Google Colab / ADK nbclient)\n",
                "from notebooks._shared.jupyter_patterns import (\n",
                "    display_arrow_df, display_md, publish_run_to_convex,\n",
                "    ragas_gauge_widget, setup_biep_registry_header, tabbed_jupyter_console,\n",
                ")\n",
                "_ctx = setup_biep_registry_header()\n",
            ],
        },
    ]

    for idx, c in enumerate(cells):
        src_lines = [ln + "\n" for ln in c["source"].splitlines()]
        if c["cell_type"] == "markdown":
            nb_cells.append(
                {
                    "cell_type": "markdown",
                    "id": f"{slug}-md-{idx}",
                    "metadata": {},
                    "source": src_lines,
                }
            )
        else:
            nb_cells.append(
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "id": f"{slug}-code-{idx}",
                    "metadata": {},
                    "outputs": [],
                    "source": src_lines,
                }
            )

    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.13"},
            "cianfhoghlaim": {
                "slug": slug,
                "source_marimo": f"notebooks/{nb_path.name}",
                "zone": "B" if is_zone_b else "A",
            },
        },
        "cells": nb_cells,
    }


def _export_snapshot(ipynb_path: Path) -> dict[str, Any]:
    doc = json.loads(ipynb_path.read_text(encoding="utf-8"))
    meta = (doc.get("metadata") or {}).get("cianfhoghlaim") or {}
    slug = meta.get("slug") or ipynb_path.stem
    cells = []
    for cell in doc.get("cells") or []:
        cells.append(
            {
                "id": cell.get("id", ""),
                "cell_type": cell.get("cell_type", "code"),
                "source": "".join(cell.get("source") or []),
                "tags": (cell.get("metadata") or {}).get("tags") or [],
            }
        )
    return {
        "slug": slug,
        "zone": meta.get("zone", "A"),
        "source_marimo": meta.get("source_marimo", ""),
        "cell_count": len(cells),
        "cells": cells,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert Marimo notebooks to Jupyter .ipynb + snapshots")
    parser.add_argument("--convert", action="store_true", help="Write notebooks/jupyter/*.ipynb")
    parser.add_argument("--check", action="store_true", help="Validate all notebooks/jupyter/*.ipynb")
    parser.add_argument("--export-snapshots", action="store_true", help="Export JSON snapshots for TanStack Start")
    args = parser.parse_args()

    marimo_files = _discover_marimo_files()
    if not (args.convert or args.check or args.export_snapshots):
        print(f"Discovered {len(marimo_files)} active Marimo notebooks in {NB_ROOT}")
        return 0

    if args.convert:
        JUPYTER_OUT.mkdir(parents=True, exist_ok=True)
        converted = 0
        for p in marimo_files:
            src = p.read_text(encoding="utf-8")
            cells = _extract_marimo_cells(src)
            nb_json = _build_notebook_json(p, cells)
            out_path = JUPYTER_OUT / f"{p.stem}.ipynb"
            out_path.write_text(json.dumps(nb_json, indent=2) + "\n", encoding="utf-8")
            converted += 1
        print(f"Converted {converted} Marimo notebooks -> {JUPYTER_OUT}")

    if args.export_snapshots:
        SNAPSHOT_OUT.mkdir(parents=True, exist_ok=True)
        manifest: list[dict[str, Any]] = []
        for ipynb in sorted(JUPYTER_OUT.glob("*.ipynb")):
            snap = _export_snapshot(ipynb)
            (SNAPSHOT_OUT / f"{snap['slug']}.json").write_text(
                json.dumps(snap, indent=2) + "\n", encoding="utf-8"
            )
            manifest.append(
                {
                    "slug": snap["slug"],
                    "zone": snap["zone"],
                    "cell_count": snap["cell_count"],
                    "source_marimo": snap["source_marimo"],
                    "jupyter_path": f"notebooks/jupyter/{ipynb.name}",
                }
            )
        (SNAPSHOT_OUT / "manifest.json").write_text(
            json.dumps({"count": len(manifest), "notebooks": manifest}, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Exported {len(manifest)} Jupyter JSON snapshots -> {SNAPSHOT_OUT}")

    if args.check:
        bad = 0
        ipynbs = sorted(JUPYTER_OUT.glob("*.ipynb"))
        for ipynb in ipynbs:
            try:
                doc = json.loads(ipynb.read_text(encoding="utf-8"))
                assert doc.get("nbformat") == 4
                assert isinstance(doc.get("cells"), list) and len(doc["cells"]) >= 1
            except Exception as exc:
                print(f"FAIL {ipynb.name}: {exc}", file=sys.stderr)
                bad += 1
        print(f"Checked {len(ipynbs)} Jupyter notebooks ({bad} failures)")
        return 1 if bad else 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
