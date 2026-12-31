"""marimo notebook: 01_modules_pipeline: 4-tier College → School → Programme → Module pipeline — UoG tertiary pipeline walkthrough.

Per openspec/changes/2026-09-23-uog-tertiary-real-data-upgrade-v1/.
Pattern mirrors notebooks/ciancheiltis_en_ga_roi.py (dual-mode script,
_intro() markdown cell describing what + how + where the docs live,
_phase_status() cell querying DuckLake).

4-tier College → School → Programme → Module pipeline

Reference surfaces:
dlt_sources/british_isles/ireland/tertiary/uog/{colleges,schools,programmes,modules}.py + 
uog_to_tertiary.py bridge

Run with:
    uv run marimo edit notebooks/_shared/tertiary/walkthroughs/01_modules_pipeline.py
    uv run python notebooks/_shared/tertiary/walkthroughs/01_modules_pipeline.py --cli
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
        # 01_modules_pipeline: 4-tier College → School → Programme → Module pipeline

        This notebook walks through **4-tier College → School → Programme → Module pipeline** — what it is, how it works, where the docs live, and how to query the live DuckLake data.

        ## Reference surfaces
\n        - dlt_sources/british_isles/ireland/tertiary/uog/{colleges,schools,programmes,modules}.py\n        - uog_to_tertiary.py bridge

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

        Walkthrough `01_modules_pipeline: 4-tier College → School → Programme → Module pipeline` — fetched at {datetime.utcnow().isoformat()}.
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
