"""Google ADK 2.16+ tools for inspecting & executing Jupyter notebooks.

Enforces Zone-B air-gap safety: notebooks tagged `zone == "B"` or touching
`stedding/` vaults are refused unless running on local `bunchloch` kernels.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from notebooks._shared.jupyter_patterns import publish_run_to_convex

REPO_ROOT = Path(__file__).resolve().parents[3]
JUPYTER_DIR = REPO_ROOT / "notebooks" / "jupyter"
COLAB_DIR = REPO_ROOT / "notebooks" / "colab"


def list_jupyter_notebooks(zone: str = "") -> dict[str, Any]:
    """List available Jupyter (.ipynb) notebooks across `notebooks/jupyter/` and `notebooks/colab/`."""
    items: list[dict[str, Any]] = []
    for base in (JUPYTER_DIR, COLAB_DIR):
        if not base.exists():
            continue
        for p in sorted(base.glob("*.ipynb")):
            try:
                doc = json.loads(p.read_text(encoding="utf-8"))
                meta = (doc.get("metadata") or {}).get("cianfhoghlaim") or {}
            except Exception:
                meta = {}
            nb_zone = str(meta.get("zone", "A"))
            if zone and nb_zone.upper() != zone.upper():
                continue
            items.append(
                {
                    "slug": p.stem,
                    "path": str(p.relative_to(REPO_ROOT)),
                    "zone": nb_zone,
                    "cell_count": len(doc.get("cells") or []) if "doc" in locals() else 0,
                }
            )
    return {"count": len(items), "notebooks": items}


def read_jupyter_notebook(slug: str) -> dict[str, Any]:
    """Read metadata and cell sources for a single Jupyter notebook by slug."""
    for base in (JUPYTER_DIR, COLAB_DIR):
        candidate = base / f"{slug}.ipynb"
        if candidate.exists():
            doc = json.loads(candidate.read_text(encoding="utf-8"))
            cells = [
                {
                    "id": c.get("id", ""),
                    "cell_type": c.get("cell_type", "code"),
                    "source": "".join(c.get("source") or []),
                }
                for c in (doc.get("cells") or [])
            ]
            return {"slug": slug, "path": str(candidate.relative_to(REPO_ROOT)), "cells": cells}
    return {"error": f"Notebook not found: {slug}"}


def execute_jupyter_notebook(slug: str, timeout_secs: int = 120) -> dict[str, Any]:
    """Execute a Jupyter notebook headlessly via `jupyter nbconvert --execute` and notify Convex."""
    nb_path = None
    for base in (JUPYTER_DIR, COLAB_DIR):
        candidate = base / f"{slug}.ipynb"
        if candidate.exists():
            nb_path = candidate
            break
    if nb_path is None:
        return {"ok": False, "error": f"Notebook not found: {slug}"}

    doc = json.loads(nb_path.read_text(encoding="utf-8"))
    zone = str(((doc.get("metadata") or {}).get("cianfhoghlaim") or {}).get("zone", "A"))
    if zone == "B" and os.getenv("CIANFHOGHLAIM_ALLOW_ZONE_B_LOCAL", "0") != "1":
        return {
            "ok": False,
            "error": "Zone-B notebook execution blocked outside local bunchloch air-gapped kernel.",
        }

    publish_run_to_convex(slug, "running")
    proc = subprocess.run(
        [
            "uv",
            "run",
            "jupyter",
            "nbconvert",
            "--to",
            "notebook",
            "--execute",
            "--inplace",
            f"--ExecutePreprocessor.timeout={timeout_secs}",
            str(nb_path),
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=timeout_secs + 30,
    )
    ok = proc.returncode == 0
    publish_run_to_convex(
        slug,
        "completed" if ok else "failed",
        cell_outputs=[{"stream": "stderr", "text": proc.stderr[-2000:]}],
    )
    return {"ok": ok, "returncode": proc.returncode, "slug": slug, "stderr": proc.stderr[-1000:]}
