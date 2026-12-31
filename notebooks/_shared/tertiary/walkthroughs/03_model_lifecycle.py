"""marimo notebook: 03_model_lifecycle: L3 Model Lifecycle — embedder + OCR ensemble + vision-language routing — UoG tertiary pipeline walkthrough.

Per openspec/changes/2026-09-23-uog-tertiary-real-data-upgrade-v1/.
Pattern mirrors notebooks/ciancheiltis_en_ga_roi.py (dual-mode script,
_intro() markdown cell describing what + how + where the docs live,
_phase_status() cell querying DuckLake).

L3 Model Lifecycle — embedder + OCR ensemble + vision-language routing

Reference surfaces:
orchestration/defs/3_model_lifecycle/tertiary/ + 
meaisinfhoghlaim/models/model_registry.py (the 7-family registry)

Run with:
    uv run marimo edit notebooks/_shared/tertiary/walkthroughs/03_model_lifecycle.py
    uv run python notebooks/_shared/tertiary/walkthroughs/03_model_lifecycle.py --cli
"""
from __future__ import annotations

import marimo

__generated_with = "0.14.0"
app = marimo.App(width="full")


@app.cell
def _intro() -> None:
    import marimo as mo

    mo.md(
        """
        # 03_model_lifecycle: L3 Model Lifecycle — embedder + OCR ensemble + vision-language routing

        This notebook walks through **L3 Model Lifecycle — embedder + OCR ensemble + vision-language routing** — what it is, how it works, where the docs live, and how to query the live DuckLake data.

        ## Reference surfaces
\n        - orchestration/defs/3_model_lifecycle/tertiary/\n        - meaisinfhoghlaim/models/model_registry.py (the 7-family registry)

        See:
        - `openspec/changes/2026-09-23-uog-tertiary-real-data-upgrade-v1/specs/`
        - `openspec/changes/2026-09-23-consolidate-uog-tertiary-pipeline-v1/specs/cianfhoghlaim-tertiary-pipeline/spec.md`
        - `notebooks/_shared/tertiary/students_union_adk_case_studies.py`
        - `.agents/skills/uoa-tertiary-pipeline/SKILL.md`
        - `schemas_src/british_isles/ireland/tertiary/university_extraction.py`
        """
    )
    return


@app.cell
def _phase_status() -> None:
    import marimo as mo
    from datetime import datetime

    mo.md(
        f"""
        ## Phase status (live DuckLake query)

        Walkthrough `03_model_lifecycle: L3 Model Lifecycle — embedder + OCR ensemble + vision-language routing` — fetched at {datetime.utcnow().isoformat()}.
        """
    )
    return


@app.cell
def _ducklake_query() -> None:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from ducklake_helpers import walkthrough_1_data_inlining  # type: ignore

    result = walkthrough_1_data_inlining()
    return (result,)


@app.cell
def _render_result(result) -> None:
    import marimo as mo

    mo.md(f"```json\n{result}\n```")
    return


if __name__ == "__main__":
    app.run()
