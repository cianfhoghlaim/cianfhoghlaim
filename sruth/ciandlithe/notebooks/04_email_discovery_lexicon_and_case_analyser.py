# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo>=0.13.0", "duckdb>=1.5.5", "pandas>=2.2.0", "altair>=5.0.0"]
# ///
"""CIANDLITHE Email Discovery Lexicon, 4-Dialect Queries & Statistical Case Analyser.

Run with:
    uv run marimo edit sruth/ciandlithe/notebooks/04_email_discovery_lexicon_and_case_analyser.py --port 2719
"""
import marimo

__generated_with = "0.23.13"
app = marimo.App(width="full", app_title="CIANDLITHE — Email Discovery & Case Analyser")


@app.cell
def _setup():
    import os
    import sys
    from pathlib import Path

    import altair as alt
    import duckdb
    import marimo as mo
    import pandas as pd

    repo_root = Path(__file__).resolve().parents[3]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from sruth.ciandlithe.case_studies.private_case_engine import DEFAULT_PRIVATE_CASES_DB

    env_db = os.environ.get("CIANDLITHE_VAULT_DUCKDB_PATH", "").strip()
    db_path = Path(env_db).expanduser() if env_db else DEFAULT_PRIVATE_CASES_DB
    db_ok = db_path.is_file()

    def qdf(sql: str, params: list | None = None) -> pd.DataFrame:
        if not db_ok:
            return pd.DataFrame()
        con = duckdb.connect(str(db_path), read_only=True)
        try:
            return con.execute(sql, params or []).df()
        except Exception:
            return pd.DataFrame()
        finally:
            con.close()

    return alt, db_ok, db_path, mo, pd, qdf


@app.cell
def _controls(db_ok, db_path, mo, qdf):
    cases_df = qdf("SELECT case_id, title FROM ciandlithe_private.case_studies_catalog ORDER BY artifact_count DESC")
    opts = {"ALL CASES (Belfast + ROI + UK)": "__ALL__"}
    if not cases_df.empty:
        for _, r in cases_df.iterrows():
            opts[f"{r['case_id']}"] = str(r["case_id"])
    case_dd = mo.ui.dropdown(options=opts, value="__ALL__", label="Case Scope")
    stage_thr = mo.ui.slider(start=0.5, stop=0.95, step=0.05, value=0.80, label="Auto-Stage Threshold")
    banner = (
        mo.callout(mo.md(f"**Read-only Zero-Egress Vault:** `{db_path}`"), kind="success")
        if db_ok
        else mo.callout(mo.md(f"**Empty-State:** `{db_path}` not found."), kind="warn")
    )
    mo.vstack([mo.md("# CIANDLITHE — Email Discovery Lexicon & Statistical Case Analyser"), banner, mo.hstack([case_dd, stage_thr])])
    return case_dd, stage_thr


@app.cell
def _analysis(alt, case_dd, mo, qdf):
    cid = case_dd.value
    if cid == "__ALL__":
        ents = qdf("SELECT case_id, entity_kind, entity_value, track_isolation, safety_hold, idf_specificity_weight FROM ciandlithe_private.case_search_entities ORDER BY idf_specificity_weight DESC LIMIT 300")
        qrys = qdf("SELECT case_id, dialect, entity_count, includes_criminal_hold_terms, query_text FROM ciandlithe_private.case_email_search_queries ORDER BY case_id, dialect")
        stats = qdf("SELECT case_id, currency, track_id, corroboration_index, timeline_p50_months, quantum_p10, quantum_p50, quantum_p90, nipso_non_stay_warning FROM ciandlithe_private.case_statistical_estimates ORDER BY corroboration_index DESC")
    else:
        ents = qdf("SELECT case_id, entity_kind, entity_value, track_isolation, safety_hold, idf_specificity_weight FROM ciandlithe_private.case_search_entities WHERE case_id = ? ORDER BY idf_specificity_weight DESC", [cid])
        qrys = qdf("SELECT case_id, dialect, entity_count, includes_criminal_hold_terms, query_text FROM ciandlithe_private.case_email_search_queries WHERE case_id = ? ORDER BY dialect", [cid])
        stats = qdf("SELECT case_id, currency, track_id, corroboration_index, timeline_p50_months, quantum_p10, quantum_p50, quantum_p90, nipso_non_stay_warning FROM ciandlithe_private.case_statistical_estimates WHERE case_id = ?", [cid])

    chart = None
    if not stats.empty:
        chart = (
            alt.Chart(stats)
            .mark_bar()
            .encode(
                x=alt.X("corroboration_index:Q", title="Corroboration Index"),
                y=alt.Y("case_id:N", sort="-x", title="Case"),
                color=alt.Color("currency:N", title="Currency"),
                tooltip=["case_id", "currency", "track_id", "quantum_p50", "nipso_non_stay_warning"],
            )
            .properties(height=360, title="Case Corroboration Index (Currency-Locked GBP vs EUR, reference_only=True)")
        )

    mo.vstack([
        mo.md("## Statistical Corroboration & Currency-Locked Quantum"),
        mo.ui.altair_chart(chart) if chart is not None else mo.md("_No statistical estimates available yet._"),
        mo.ui.table(stats) if not stats.empty else mo.md("_Empty._"),
        mo.md("## Ready-to-Paste Multi-Dialect Queries (Gmail / Outlook KQL / FTS / RRF)"),
        mo.ui.table(qrys) if not qrys.empty else mo.md("_Run `vault_cli --stage extract-lexicon`._"),
        mo.md("## Extracted NLP Search Entities (Top 300)"),
        mo.ui.table(ents) if not ents.empty else mo.md("_Empty._"),
    ])
    return


if __name__ == "__main__":
    app.run()
