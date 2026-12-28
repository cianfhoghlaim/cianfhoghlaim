# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo>=0.13.0", "duckdb>=1.5.5", "pandas>=2.2.0"]
# ///
"""CIANDLITHE Interactive Control Pane & Duck Triad Workbench (Zero-Egress).

5-tab reactive Marimo control panel over `stedding/dlithe_vault/ciandlithe_private_cases.duckdb`:
  1. 3-Plane Health & 12-Check Self-Healing Flight
  2. 8-Account Multi-Provider Email Registry & Drop Status
  3. Allowlisted `vault_cli` Stage Runner (dry-run default)
  4. Cross-Zone Guarded SQL Explorer (Private DuckDB × Zone-A Frozen DuckLake Parquet)
  5. Private DuckLake Parquet Snapshots & Custody Ledger

Run with:
    uv run marimo edit sruth/ciandlithe/notebooks/00_ciandlithe_control_pane_and_duck_triad.py --port 2718
"""
import marimo

__generated_with = "0.23.13"
app = marimo.App(width="full", app_title="CIANDLITHE — Control Pane & Duck Triad")


@app.cell
def _setup():
    import os
    import sys
    from pathlib import Path
    from types import SimpleNamespace

    import marimo as mo
    import pandas as pd

    repo_root = Path(__file__).resolve().parents[3]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from sruth.ciandlithe.case_studies.ciandlithe_duck_triad import (
        ANALYSER_SQL_PRESETS,
        execute_guarded_vault_sql,
        get_control_pane_snapshot,
        run_private_self_healing_flight,
    )
    from sruth.ciandlithe.case_studies.private_case_engine import (
        DEFAULT_DLITHE_VAULT_ROOT,
        DEFAULT_PRIVATE_CASES_DB,
    )
    from sruth.ciandlithe.case_studies.vault_cli import run_pipeline

    env_db = os.environ.get("CIANDLITHE_VAULT_DUCKDB_PATH", "").strip()
    db_path = Path(env_db).expanduser() if env_db else DEFAULT_PRIVATE_CASES_DB
    return (
        ANALYSER_SQL_PRESETS,
        DEFAULT_DLITHE_VAULT_ROOT,
        SimpleNamespace,
        db_path,
        execute_guarded_vault_sql,
        get_control_pane_snapshot,
        mo,
        pd,
        run_pipeline,
        run_private_self_healing_flight,
    )


@app.cell
def _header(db_path, get_control_pane_snapshot, mo):
    snap = get_control_pane_snapshot(db_path=db_path, skip_probe=True)
    banner = (
        mo.callout(mo.md(f"**Connected (Zero-Egress, Zone-B):** `{db_path}` · Custody: `{snap['custody_summary']['status']}` ({snap['custody_summary']['entries_checked']} entries)"), kind="success")
        if snap["db_exists"]
        else mo.callout(mo.md(f"**Empty-State Fallback:** `{db_path}` not found locally. Set `CIANDLITHE_VAULT_DUCKDB_PATH` or run `vault_cli --stage intake`."), kind="warn")
    )
    mo.vstack([mo.md("# CIANDLITHE — Control Pane & Duck Triad (Zero-Egress)"), banner])
    return (snap,)


@app.cell
def _tabs(
    ANALYSER_SQL_PRESETS,
    DEFAULT_DLITHE_VAULT_ROOT,
    SimpleNamespace,
    db_path,
    execute_guarded_vault_sql,
    mo,
    pd,
    run_pipeline,
    run_private_self_healing_flight,
    snap,
):
    heal_btn = mo.ui.run_button(label="Run 12-Check Self-Healing Flight & Export Local Snapshots")
    preset_dd = mo.ui.dropdown(
        options={p["label"]: p["sql"] for p in ANALYSER_SQL_PRESETS},
        value=ANALYSER_SQL_PRESETS[0]["label"],
        label="Curated SQL Preset",
    )
    sql_box = mo.ui.text_area(value=ANALYSER_SQL_PRESETS[0]["sql"], rows=4, full_width=True, label="Guarded Read-Only SQL")
    run_sql_btn = mo.ui.run_button(label="Execute Read-Only Query")
    stage_dd = mo.ui.dropdown(
        options=["self-heal", "intake", "email-sync", "extract-lexicon", "discover-emails", "case-stats"],
        value="discover-emails",
        label="vault_cli Stage",
    )
    dry_sw = mo.ui.switch(value=True, label="Dry-Run (no DB writes)")
    run_stage_btn = mo.ui.run_button(label="Run Stage")

    if heal_btn.value:
        flight_res = run_private_self_healing_flight(db_path=db_path, heal=True, export_private_snapshots=True)
    else:
        flight_res = snap.get("flight")

    flight_tbl = pd.DataFrame(flight_res["checks"]) if (flight_res and flight_res.get("checks")) else pd.DataFrame()
    tab1 = mo.vstack([heal_btn, mo.ui.table(flight_tbl) if not flight_tbl.empty else mo.md("_Click above to run the 12-check flight._")])

    acc_tbl = pd.DataFrame(snap.get("email_accounts") or [])
    tab2 = mo.vstack([mo.md(f"**Exports drop dir:** `{snap['exports_dir']}`"), mo.ui.table(acc_tbl) if not acc_tbl.empty else mo.md("_No email accounts registered yet._")])

    stage_out = None
    if run_stage_btn.value:
        stage_out = run_pipeline(
            SimpleNamespace(
                stage=stage_dd.value,
                vault_root=DEFAULT_DLITHE_VAULT_ROOT,
                db_path=db_path,
                case_id=None,
                out_dir=None,
                dry_run=dry_sw.value,
                limit=None,
                max_pdfs=None,
                no_diarization=True,
            )
        )
    tab3 = mo.vstack([mo.hstack([stage_dd, dry_sw, run_stage_btn]), mo.json(stage_out) if stage_out else mo.md("_Select a stage and click Run._")])

    sql_res = execute_guarded_vault_sql(db_path=db_path, sql=sql_box.value or preset_dd.value) if run_sql_btn.value else None
    sql_df = pd.DataFrame(sql_res["rows"], columns=sql_res["columns"]) if (sql_res and sql_res.get("ok")) else pd.DataFrame()
    tab4 = mo.vstack([preset_dd, sql_box, run_sql_btn, mo.ui.table(sql_df) if not sql_df.empty else mo.md(f"_{sql_res.get('error') if sql_res else 'Click Execute to query local DuckDB + Zone-A BLIG Parquet.'}_")])

    snap_df = pd.DataFrame(snap.get("private_snapshots") or [])
    tab5 = mo.vstack([mo.md(f"**Private snapshots dir:** `{snap['snapshots_dir']}`"), mo.ui.table(snap_df) if not snap_df.empty else mo.md("_Run self-heal to generate ZSTD Parquet snapshots._")])

    mo.ui.tabs({
        "1. Self-Healing Flight": tab1,
        "2. Email Accounts (8)": tab2,
        "3. Stage Runner": tab3,
        "4. Cross-Zone SQL": tab4,
        "5. Snapshots & Custody": tab5,
    })
    return


if __name__ == "__main__":
    app.run()
