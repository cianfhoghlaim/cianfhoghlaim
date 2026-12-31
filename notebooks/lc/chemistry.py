# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "marimo>=0.13.0",
#   "duckdb>=1.5.5",
#   "ibis-framework[duckdb]>=9.0.0",
#   "pandas>=2.2.0",
#   "altair>=5.0.0",
# ]
# ///
"""Leaving Certificate Chemistry — Live DuckLake 1.1 Mandatory Experiments, Apparatus Diagrams & Tuatha Provenance Notebook."""
import marimo

__generated_with = "0.14.10"
app = marimo.App(width="wide", app_title="LC Chemistry — Experiments & Apparatus Pipeline")


@app.cell
def _setup():
    import altair as alt
    import marimo as mo
    import pandas as pd

    from notebooks._shared.db import connect_md
    from notebooks._shared.marimo_patterns import setup_biep_registry_header
    from notebooks._shared.subject_notebook_engine import (
        load_anam_media_descriptors,
        load_official_documents_for_subject,
        load_provenance_audit_trail,
        load_subject_practical_items,
        render_pdf_page_preview_html,
        render_workbench_diagram_svg,
    )

    registry_ctx = setup_biep_registry_header()
    conn = connect_md()
    return (
        alt,
        conn,
        load_anam_media_descriptors,
        load_official_documents_for_subject,
        load_provenance_audit_trail,
        load_subject_practical_items,
        mo,
        pd,
        registry_ctx,
        render_pdf_page_preview_html,
        render_workbench_diagram_svg,
    )


@app.cell
def _header(mo, registry_ctx):
    jur_select = mo.ui.dropdown(
        options=["IE", "EN", "SC", "WL", "NI", "IM"],
        value="IE",
        label="Jurisdiction",
    )
    ga_toggle = mo.ui.switch(value=True, label="Bilingual Gaeilge / Celtic Apparatus Labels (+50% ANAM)")
    mo.vstack(
        [
            mo.md(
                f"# Chemistry (`LC-CHEM-LO`) — Syllabus, Mandatory Experiments & Apparatus Pipeline  \n"
                f"Default Offline/Tiered LLM: `{registry_ctx['default_llm']}` · "
                f"Registered Pydantic v2 Classes: `{registry_ctx['structured_class_count']}` · DLT Sources: `{registry_ctx['dlt_source_count']}`"
            ),
            mo.hstack([jur_select, ga_toggle], gap=2),
        ]
    )
    return ga_toggle, jur_select


@app.cell
def _corpus_and_experiments(
    conn,
    jur_select,
    load_official_documents_for_subject,
    load_provenance_audit_trail,
    load_subject_practical_items,
    mo,
    pd,
):
    docs = load_official_documents_for_subject("chemistry", conn)
    experiments = load_subject_practical_items("chemistry", jur_select.value, conn)
    audit_hist = load_provenance_audit_trail("stem_chemistry_experiments", conn)

    df_docs = pd.DataFrame(docs)
    df_exps = pd.DataFrame(experiments)
    exp_options = {
        f"[{row.get('code') or row.get('experiment_number') or row.get('experiment_id')}] {row.get('title_en', '')}": idx
        for idx, row in enumerate(experiments)
    }
    exp_picker = mo.ui.dropdown(
        options=exp_options,
        value=next(iter(exp_options.keys())),
        label="Inspect Mandatory Chemistry Experiment",
    )
    mo.vstack(
        [
            mo.md(f"## 1. Official Indexed Chemistry Documents (`{len(docs)}` PDFs) & Extracted Practicals (`{len(experiments)}`)"),
            mo.ui.table(df_docs, page_size=5),
            mo.ui.table(df_exps, page_size=8),
            exp_picker,
        ]
    )
    return audit_hist, df_docs, df_exps, exp_picker, experiments


@app.cell
def _diagram_and_pdf_side_by_side(
    alt,
    audit_hist,
    conn,
    exp_picker,
    experiments,
    ga_toggle,
    load_anam_media_descriptors,
    mo,
    pd,
    render_pdf_page_preview_html,
    render_workbench_diagram_svg,
):
    chosen = experiments[int(exp_picker.value or 0)]
    anam_rows = load_anam_media_descriptors(conn)
    pdf_card = render_pdf_page_preview_html(chosen)
    svg_card = render_workbench_diagram_svg(chosen, anam_rows[0], use_vernacular=bool(ga_toggle.value))

    df_metrics = pd.DataFrame(
        [
            {"stage": "Official PDFs", "count": len(load_anam_media_descriptors(conn)) + len(experiments)},
            {"stage": "Extracted Practicals", "count": len(experiments)},
            {"stage": "DuckLake Snapshots", "count": len(audit_hist)},
        ]
    )
    chart = (
        alt.Chart(df_metrics)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(x=alt.X("stage:N", sort=None), y=alt.Y("count:Q"), color=alt.Color("stage:N"))
        .properties(title="Live DuckLake 1.1 Chemistry Coverage", width=360, height=180)
    )

    mo.vstack(
        [
            mo.md("## 2. Source PDF Page BBox vs. Generated Labeled Apparatus Diagram"),
            mo.hstack([mo.Html(pdf_card), mo.Html(svg_card)], widths=[1, 1], gap=1.5),
            mo.hstack([mo.ui.altair_chart(chart), mo.ui.table(pd.DataFrame(audit_hist), page_size=4)], gap=1.5),
        ]
    )
    return chart, chosen


if __name__ == "__main__":
    from notebooks._shared.marimo_patterns import cli_argparser_biep, cli_main_if_argv

    def _cli_main(argv=None):
        import json

        parser = cli_argparser_biep("notebooks_lc_chemistry.py")
        args = parser.parse_args(argv)
        from notebooks._shared.subject_notebook_engine import (
            load_official_documents_for_subject,
            load_subject_practical_items,
        )

        docs = load_official_documents_for_subject("chemistry")
        exps = load_subject_practical_items("chemistry", "IE")
        payload = {
            "notebook": "notebooks/lc/chemistry.py",
            "milestone": args.milestone,
            "asset_check": args.asset_check,
            "jurisdiction": args.jurisdiction,
            "official_doc_count": len(docs),
            "mandatory_experiment_count": len(exps),
            "status": "ok",
        }
        if args.output == "json":
            print(json.dumps(payload, indent=2))
        else:
            for k, v in payload.items():
                print(f"{k:30s} {v}")
        return 0

    cli_main_if_argv(_cli_main, app)
