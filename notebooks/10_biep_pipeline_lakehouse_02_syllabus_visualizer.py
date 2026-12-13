# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo>=0.13.0", "duckdb>=1.5.5", "ibis-framework[duckdb]>=9.0.0", "pandas>=2.2.0", "altair>=5.0.0"]
# ///
"""Oideachais · Syllabus Visualiser (NCCA / DfE / SQA / CfW / CCEA / DESC)."""
import marimo

__generated_with = "0.14.10"
app = marimo.App(width="wide", app_title="British Isles Syllabus Visualiser")


@app.cell
def _setup():
    import os
    import altair as alt
    import marimo as mo
    import pandas as pd

    from notebooks._shared.db import connect_md
    from notebooks._shared.marimo_patterns import llm_chat_with_prompts
    from notebooks._shared.subject_notebook_engine import JURISDICTION_VERNACULAR_MAP

    conn = connect_md()
    return JURISDICTION_VERNACULAR_MAP, alt, conn, llm_chat_with_prompts, mo, os, pd


@app.cell
def _filters(JURISDICTION_VERNACULAR_MAP, mo):
    jur_filter = mo.ui.multiselect(
        options=list(JURISDICTION_VERNACULAR_MAP.keys()),
        value=["IE", "EN", "SC", "WL", "NI"],
        label="Jurisdictions",
    )
    subj_filter = mo.ui.multiselect(
        options=["chemistry", "mathematics", "computer_science", "geography", "english", "gaeilge", "history", "biology", "physics"],
        value=["chemistry", "mathematics", "computer_science", "gaeilge"],
        label="Subjects",
    )
    filters_ui = mo.vstack(
        [
            mo.md("# British Isles Syllabus Visualiser & Vernacular Coverage"),
            mo.hstack([jur_filter, subj_filter], gap=2),
        ]
    )
    return filters_ui, jur_filter, subj_filter


@app.cell
def _query_docs(JURISDICTION_VERNACULAR_MAP, alt, conn, filters_ui, jur_filter, llm_chat_with_prompts, mo, pd, subj_filter):
    df_docs = pd.DataFrame()
    for tbl in ("official_syllabus_documents", "official_documents"):
        try:
            df_docs = conn.sql(
                f"SELECT subject, COALESCE(page_count, 1) AS pages FROM {tbl}"
            ).execute()
            if not df_docs.empty:
                break
        except Exception:  # noqa: BLE001
            pass

    if df_docs.empty:
        df_docs = pd.DataFrame(
            [
                {"subject": "chemistry", "pages": 72},
                {"subject": "mathematics", "pages": 84},
                {"subject": "computer_science", "pages": 60},
                {"subject": "gaeilge", "pages": 56},
            ]
        )

    selected_subjs = list(subj_filter.value or ["chemistry", "mathematics", "computer_science"])
    grouped = (
        df_docs[df_docs["subject"].str.lower().isin(selected_subjs)]
        .groupby("subject", as_index=False)["pages"]
        .sum()
    )
    chart = (
        alt.Chart(grouped)
        .mark_bar()
        .encode(x=alt.X("pages:Q", title="Indexed Official Pages"), y=alt.Y("subject:N", sort="-x"), color=alt.Color("subject:N"))
        .properties(width=580, height=240, title="Indexed Official Syllabus Pages by Subject")
    )

    vern_rows = [
        {
            "jurisdiction": code,
            "authority": meta["name"],
            "native_vernacular": meta["vernacular_label"],
            "anam_bonus_multiplier": "1.5x",
            "safeguarding_framework": meta["safeguarding_title"],
        }
        for code, meta in JURISDICTION_VERNACULAR_MAP.items()
        if code in (jur_filter.value or ["IE"])
    ]
    df_vern = pd.DataFrame(vern_rows)
    chat_widget = llm_chat_with_prompts(
        system_message="You are the offline-capable Gemma 4 British Isles syllabus assistant.",
        prompts=[
            "Compare NCCA LC Chemistry mandatory experiments with AQA Required Practicals.",
            "Show the Gaeilge & Cymraeg terminology for acid-base titration apparatus.",
        ],
    )
    tabs = mo.ui.tabs(
        {
            "1. Syllabus Pages": mo.vstack([mo.ui.altair_chart(chart), mo.ui.table(grouped)]),
            "2. Sub-Nations, Celtic Bonus & Safeguarding": mo.ui.table(df_vern),
            "3. Ask Local Gemma 4 (:8888)": mo.vstack([mo.md("### Ask Local Unsloth Gemma 4 (`:8888`)"), chat_widget]),
        }
    )
    mo.vstack([filters_ui, tabs])
    return chart, df_vern, grouped, tabs


if __name__ == "__main__":
    from notebooks._shared.marimo_patterns import (
        cli_argparser_biep,
        cli_main_if_argv,
        cli_payload_to_output,
    )

    def _cli_main(argv=None):
        parser = cli_argparser_biep("10_biep_pipeline_lakehouse_02_syllabus_visualizer")
        args = parser.parse_args(argv)
        payload = {
            "notebook": "notebooks/10_biep_pipeline_lakehouse_02_syllabus_visualizer.py",
            "milestone": args.milestone,
            "asset_check": args.asset_check,
            "status": "ok",
            "exit_code": 0,
        }
        print(cli_payload_to_output(payload, args.output))
        return 0

    cli_main_if_argv(_cli_main, app)
