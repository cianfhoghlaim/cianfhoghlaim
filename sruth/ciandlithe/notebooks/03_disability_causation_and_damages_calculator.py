# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo>=0.13.0", "duckdb>=1.5.5", "pandas>=2.2.0", "altair>=5.0.0"]
# ///
"""CIANDLITHE Disability Causation & Damages Reference Calculator (Zero-Egress).

Covers:
  1. NI Green Book (6th Ed., GBP) vs ROI Judicial Council PI Guidelines (EUR)
     reference-only bracket selector.
  2. NI 3-yr / 6-yr vs ROI 2-yr / PIAB stop-clock limitation countdown via
     `compute_limitation_deadlines()`.
  3. Special damages ledger rollup (`ciandlithe_private.case_damages_ledger`) and
     disability harm ledger summary (`ciandlithe_private.case_disability_harm_ledger`).

All valuation figures are strictly `reference_only=True` and require counsel review.
DuckDB path is resolved from `CIANDLITHE_VAULT_DUCKDB_PATH` with empty-state fallback.
"""
import marimo

__generated_with = "0.14.10"
app = marimo.App(width="full", app_title="CIANDLITHE — Disability Causation & Damages Calculator")


@app.cell
def _setup():
    import os
    import sys
    from datetime import date
    from pathlib import Path

    import altair as alt
    import duckdb
    import marimo as mo
    import pandas as pd

    repo_root = Path(__file__).resolve().parents[3]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from sruth.ciandlithe.case_studies.vault_labeler import (
        NI_GREEN_BOOK_6TH_ED_BRACKETS,
        ROI_JC_PI_GUIDELINES_BRACKETS,
        compute_limitation_deadlines,
    )

    db_env = os.environ.get("CIANDLITHE_VAULT_DUCKDB_PATH", "").strip()
    if db_env:
        db_path = Path(db_env).expanduser()
    else:
        _default_db = Path(__file__).resolve().parents[4] / "stedding" / "dlithe_vault" / "ciandlithe_private_cases.duckdb"
        db_path = _default_db if _default_db.is_file() else None
        db_env = str(_default_db) if db_path else ""
    db_available = bool(db_path and db_path.is_file())

    def query_df(sql: str) -> pd.DataFrame:
        if not db_available or db_path is None:
            return pd.DataFrame()
        con = duckdb.connect(str(db_path), read_only=True)
        try:
            return con.execute(sql).df()
        except Exception:
            return pd.DataFrame()
        finally:
            con.close()

    return (
        NI_GREEN_BOOK_6TH_ED_BRACKETS,
        ROI_JC_PI_GUIDELINES_BRACKETS,
        alt,
        compute_limitation_deadlines,
        date,
        db_available,
        db_env,
        mo,
        pd,
        query_df,
    )


@app.cell
def _header_and_controls(date, db_available, db_env, mo):
    jurisdiction_ui = mo.ui.dropdown(
        options=["NI", "ROI"],
        value="NI",
        label="Jurisdiction",
    )
    cause_type_ui = mo.ui.dropdown(
        options=["personal_injury", "tort", "contract", "defamation"],
        value="personal_injury",
        label="Cause of Action",
    )
    event_date_ui = mo.ui.text(
        value="2024-06-01",
        label="Event Date (YYYY-MM-DD)",
    )
    dok_ui = mo.ui.text(
        value="",
        label="Date of Knowledge (optional, YYYY-MM-DD)",
    )
    as_of_ui = mo.ui.text(
        value=date.today().isoformat(),
        label="As-Of Date (YYYY-MM-DD)",
    )

    banner = mo.callout(
        mo.md(
            f"**Connected (read-only, zero-egress):** `{db_env}`"
            if db_available
            else "**Empty-state fallback active.** Interactive bracket & limitation calculators "
            "work offline; set `CIANDLITHE_VAULT_DUCKDB_PATH` to roll up live ledger tables."
        ),
        kind="success" if db_available else "warn",
    )
    mo.vstack(
        [
            mo.md("# CIANDLITHE — Disability Causation & Damages Calculator"),
            mo.md(
                "_Reference-only indicative brackets (`reference_only=True`, "
                "`analyst_review_required=True`). Verify current editions with counsel._"
            ),
            banner,
            mo.hstack([jurisdiction_ui, cause_type_ui, event_date_ui, dok_ui, as_of_ui], gap=1.5),
        ]
    )
    return as_of_ui, cause_type_ui, dok_ui, event_date_ui, jurisdiction_ui


@app.cell
def _bracket_selector(
    NI_GREEN_BOOK_6TH_ED_BRACKETS,
    ROI_JC_PI_GUIDELINES_BRACKETS,
    jurisdiction_ui,
    mo,
):
    bracket_table = (
        NI_GREEN_BOOK_6TH_ED_BRACKETS
        if jurisdiction_ui.value == "NI"
        else ROI_JC_PI_GUIDELINES_BRACKETS
    )
    bracket_keys = list(bracket_table.keys())
    bracket_ui = mo.ui.dropdown(
        options=bracket_keys,
        value=bracket_keys[0],
        label="Reference Damages Bracket",
    )
    special_damages_ui = mo.ui.number(
        start=0,
        stop=1000000,
        step=250,
        value=0,
        label="Manual Special Damages Adjustment (optional)",
    )
    mo.vstack(
        [
            mo.md(
                f"## 1. {'NI Green Book (6th Ed., GBP)' if jurisdiction_ui.value == 'NI' else 'ROI Judicial Council PI Guidelines (EUR)'} Selector"
            ),
            mo.hstack([bracket_ui, special_damages_ui], gap=2),
        ]
    )
    return bracket_table, bracket_ui, special_damages_ui


@app.cell
def _bracket_and_limitation_output(
    as_of_ui,
    bracket_table,
    bracket_ui,
    cause_type_ui,
    compute_limitation_deadlines,
    dok_ui,
    event_date_ui,
    jurisdiction_ui,
    mo,
    special_damages_ui,
):
    selected = bracket_table[bracket_ui.value]
    currency = selected["currency"]
    low = float(selected["low"])
    high = float(selected["high"])
    midpoint = (low + high) / 2.0
    manual_special = float(special_damages_ui.value or 0.0)

    try:
        limitation = compute_limitation_deadlines(
            jurisdiction_ui.value,
            event_date_ui.value.strip(),
            cause_type=cause_type_ui.value,
            date_of_knowledge_iso=dok_ui.value.strip() or None,
            as_of_date_iso=as_of_ui.value.strip() or None,
        )
        lim_kind = (
            "danger"
            if limitation["alert_level"] in {"EXPIRED", "CRITICAL_90D"}
            else ("warn" if limitation["alert_level"] == "WARNING_180D" else "success")
        )
        stop_clock = (
            f"\n\n**Stop-clock note:** {limitation['stop_clock_note']}"
            if limitation.get("stop_clock_note")
            else ""
        )
        lim_view = mo.callout(
            mo.md(
                f"**Alert:** `{limitation['alert_level']}` | "
                f"**Authority:** {limitation['statute_authority']} | "
                f"**Limit:** `{limitation['years_limit']:.0f}` yr(s) | "
                f"**Expiry:** `{limitation['limitation_expiry_iso']}` | "
                f"**Days Remaining:** `{limitation['days_remaining']}`"
                f"{stop_clock}"
            ),
            kind=lim_kind,
        )
    except Exception as exc:
        limitation = None
        lim_view = mo.callout(
            mo.md(f"Invalid date input for limitation calculator: `{exc}`"),
            kind="danger",
        )

    mo.vstack(
        [
            mo.hstack(
                [
                    mo.stat(label=f"Bracket Low ({currency})", value=f"{low:,.0f}"),
                    mo.stat(label=f"Bracket Midpoint ({currency})", value=f"{midpoint:,.0f}"),
                    mo.stat(label=f"Bracket High ({currency})", value=f"{high:,.0f}"),
                    mo.stat(
                        label=f"Midpoint + Special ({currency})",
                        value=f"{midpoint + manual_special:,.0f}",
                    ),
                ],
                gap=1.5,
            ),
            mo.md(f"**Source:** {selected['source']} (`severity_band={selected['severity_band']}`)"),
            mo.md("## 2. Limitation Countdown (NI 3-yr/6-yr vs ROI 2-yr/PIAB)"),
            lim_view,
        ]
    )
    return currency, high, limitation, low, manual_special, midpoint, selected


@app.cell
def _ledger_rollup(alt, mo, pd, query_df):
    damages_df = query_df(
        """
        SELECT
            damages_id, case_id, jurisdiction, head_of_loss, bracket_source,
            currency, low_amount, high_amount, midpoint_amount, severity_band,
            reference_only, analyst_review_required
        FROM ciandlithe_private.case_damages_ledger
        """
    )
    harm_df = query_df(
        """
        SELECT
            harm_id, case_id, condition_domain,
            clinical_corroboration_level, analyst_review_required
        FROM ciandlithe_private.case_disability_harm_ledger
        """
    )
    if damages_df.empty:
        rollup_df = pd.DataFrame(
            columns=["jurisdiction", "currency", "head_count", "total_low", "total_midpoint", "total_high"]
        )
    else:
        rollup_df = (
            damages_df.groupby(["jurisdiction", "currency"], as_index=False)
            .agg(
                head_count=("damages_id", "count"),
                total_low=("low_amount", "sum"),
                total_midpoint=("midpoint_amount", "sum"),
                total_high=("high_amount", "sum"),
            )
            .sort_values(["jurisdiction", "currency"])
        )

    rollup_chart = (
        alt.Chart(rollup_df.melt(id_vars=["jurisdiction", "currency"], value_vars=["total_low", "total_midpoint", "total_high"]))
        .mark_bar()
        .encode(
            x=alt.X("jurisdiction:N", title="Jurisdiction"),
            y=alt.Y("value:Q", title="Indicative Amount (native currency)"),
            color=alt.Color("variable:N", title="Band"),
            tooltip=["jurisdiction", "currency", "variable", "value"],
        )
        .properties(width=480, height=220, title="Damages Ledger Rollup (Native Currency)")
    )

    harm_summary_df = (
        harm_df.groupby(["condition_domain", "clinical_corroboration_level"], as_index=False)
        .size()
        .rename(columns={"size": "link_count"})
        if not harm_df.empty
        else pd.DataFrame(columns=["condition_domain", "clinical_corroboration_level", "link_count"])
    )

    mo.vstack(
        [
            mo.md("## 3. Special Damages Ledger Rollup & Disability Harm Summary"),
            mo.ui.altair_chart(rollup_chart) if not rollup_df.empty else mo.md("_No `case_damages_ledger` rows loaded._"),
            mo.ui.table(rollup_df, page_size=10),
            mo.md("### Disability Causation Ledger Coverage"),
            mo.ui.table(harm_summary_df, page_size=10) if not harm_summary_df.empty else mo.md("_No `case_disability_harm_ledger` rows loaded._"),
        ]
    )
    return damages_df, harm_df, harm_summary_df, rollup_chart, rollup_df


if __name__ == "__main__":
    app.run()
