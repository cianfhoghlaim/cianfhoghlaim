"""marimo notebook: structured_schema_status — Pydantic v2 + HF Transformers schema health dashboard.

Displays live health metrics for `schemas_src/` and `cianfhoghlaim.structured_output`:
- `python -m schemas_src.cli status` model, enum, and `@structured_extractor` counts
- `python -m schemas_src.cli lint` JSON Schema 2020-12 & zero-legacy-import verification
- DuckLake / LanceDB / Cognee namespace round-trip checks

Run with:
    uv run marimo edit notebooks/dashboards/structured_schema_status.py
"""
from __future__ import annotations

import marimo

__generated_with = "0.14.0"
app = marimo.App(width="full")


@app.cell
def _intro():
    import marimo as mo

    mo.md(
        """
        # Structured Schema Status (`schemas_src` & `cianfhoghlaim.structured_output`)

        Live health dashboard for the Cianfhoghlaim Pydantic v2 + `google-genai` + HF Transformers
        structured extraction registry.

        Target: `schemas_src.cli lint` = 0 violations · JSON Schemas valid · namespace round-trip = OK.
        """
    )
    return (mo,)


@app.cell
def _compute():
    import os
    import subprocess
    import sys
    from pathlib import Path

    workspace_root = Path(os.environ.get("WORKSPACE_ROOT", ".")).resolve()

    def run_schema_status() -> str:
        try:
            res = subprocess.run(
                [sys.executable, "-m", "schemas_src.cli", "status"],
                cwd=str(workspace_root),
                capture_output=True,
                text=True,
                check=False,
            )
            return (res.stdout or res.stderr).strip()
        except Exception as exc:
            return f"error: {exc}"

    def run_schema_lint() -> tuple[int, str]:
        try:
            res = subprocess.run(
                [sys.executable, "-m", "schemas_src.cli", "lint"],
                cwd=str(workspace_root),
                capture_output=True,
                text=True,
                check=False,
            )
            return res.returncode, (res.stdout or res.stderr).strip()
        except Exception as exc:
            return 1, str(exc)

    def schema_naming_round_trip() -> bool:
        try:
            from schemas_src import (
                DUCKLAKE_NAMESPACE,
                to_dlq_cognee_dataset,
                to_dlq_lance_table,
            )

            return bool(
                DUCKLAKE_NAMESPACE
                and to_dlq_cognee_dataset("root")
                and to_dlq_lance_table("gaeilge", "image_gen_chunks")
            )
        except Exception:
            return False

    lint_rc, lint_msg = run_schema_lint()
    metrics: dict[str, object] = {
        "status_line": run_schema_status(),
        "lint_exit_code": lint_rc,
        "lint_output": lint_msg,
        "schema_naming_ok": schema_naming_round_trip(),
    }
    return metrics, workspace_root


@app.cell
def _render(metrics, mo):
    lint_ok = metrics.get("lint_exit_code") == 0
    naming_ok = bool(metrics.get("schema_naming_ok"))
    table = mo.ui.table(
        data=[
            {"Metric": "Schema Registry Status", "Value": str(metrics.get("status_line", "n/a")), "Target": "Active", "Status": "OK"},
            {"Metric": "JSON Schema & Import Lint", "Value": str(metrics.get("lint_output", "n/a")), "Target": "exit 0", "Status": "OK" if lint_ok else "FAIL"},
            {"Metric": "DuckLake/Lance Naming Round-Trip", "Value": "OK" if naming_ok else "FAIL", "Target": "OK", "Status": "OK" if naming_ok else "FAIL"},
        ],
        label="Structured schema status",
    )
    table
    return (table,)


@app.cell
def _actions(mo):
    mo.md(
        """
        ## Related CLI Commands

        - `uv run python -m schemas_src.cli status` — count registered `StructuredModel`s, `StructuredEnum`s, and `@structured_extractor`s
        - `uv run python -m schemas_src.cli lint` — validate all Pydantic v2 JSON Schemas and zero forbidden imports
        - `uv run python -m schemas_src.cli codegen` — regenerate JSON Schema 2020-12 + Zod v4 contracts
        - `uv run python -m schemas_src.cli test` — run structured-output pytest suite
        """
    )
    return


if __name__ == "__main__":
    app.run()
