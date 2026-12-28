import marimo

__generated_with = "0.19.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import json
    from pathlib import Path

    import duckdb
    import marimo as mo

    mo.md(
        """
        # Recursive Formative Codebase Pedagogy (`cianfhoghlaim.dev_analytics`)

        Self-referential analytics tracking our own **PRIMM**
        (`PREDICT` → `INVESTIGATE` → `MODIFY` → `RUN` → `MAKE`), **NCCA 7 Key Competencies**,
        and **5-Rung Evidence Ladder** across planning, critique, implementation, and CI/GitOps.
        """
    )
    return Path, duckdb, json, mo


@app.cell
def _(Path, duckdb, json, mo):
    db_path = Path("stedding/dev_telemetry/dev_pedagogy_tracker.duckdb")
    snap_path = Path("web/apps/cianfhoghlaim-nua/public/edge-snapshots/repo-pedagogy.v1.json")

    if db_path.is_file():
        con = duckdb.connect(str(db_path), read_only=True)
        outcomes_df = con.execute(
            "SELECT directory_scope, primm_stage, evidence_rung, pitfall_observed, corrective_pattern "
            "FROM dev_analytics.formative_learning_outcomes ORDER BY recorded_at DESC"
        ).df()
        con.close()
        source_label = f"DuckDB (`{db_path}`)"
    elif snap_path.is_file():
        import pandas as pd

        payload = json.loads(snap_path.read_text(encoding="utf-8"))
        outcomes_df = pd.DataFrame(payload.get("outcomes", []))
        source_label = f"Sanitized Snapshot (`{snap_path}`)"
    else:
        import pandas as pd

        outcomes_df = pd.DataFrame()
        source_label = "No telemetry yet — run `mise run sync:pedagogy`"

    mo.md(f"**Active data source:** {source_label} · **Rows:** `{len(outcomes_df)}`")
    return (outcomes_df,)


@app.cell
def _(mo, outcomes_df):
    if outcomes_df.empty:
        view = mo.md("_Run `python3 -m dlt_sources.local.dev_pedagogy_source --export-public` to populate._")
    else:
        view = mo.ui.table(outcomes_df)
    view
    return


if __name__ == "__main__":
    app.run()
