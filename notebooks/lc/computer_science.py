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
"""Leaving Certificate Computer Science — Live DuckLake 1.1 Strands, ALTs 1-4, PRIMM Pedagogy & Architecture Infographics."""
import marimo

__generated_with = "0.14.10"
app = marimo.App(width="wide", app_title="LC Computer Science — ALTs & Infographic Pipeline")


@app.cell
def _setup():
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
def _controls(mo, registry_ctx):
    jur_select = mo.ui.dropdown(options=["IE", "EN", "SC", "WL", "NI", "IM"], value="IE", label="Jurisdiction")
    ga_toggle = mo.ui.switch(value=True, label="Bilingual Gaeilge / Celtic CS Terminology (+50% ANAM)")
    mo.vstack(
        [
            mo.md(
                f"# Computer Science (`LC-CS-LO`) — Strands 1–3, ALTs 1–4, PRIMM & Architecture Infographics  \n"
                f"Default Offline/Tiered LLM: `{registry_ctx['default_llm']}`"
            ),
            mo.hstack([jur_select, ga_toggle], gap=2),
        ]
    )
    return ga_toggle, jur_select


@app.cell
def _cs_pipeline_view(
    conn,
    ga_toggle,
    jur_select,
    load_anam_media_descriptors,
    load_official_documents_for_subject,
    load_provenance_audit_trail,
    load_subject_practical_items,
    mo,
    pd,
    render_pdf_page_preview_html,
    render_workbench_diagram_svg,
):
    docs = load_official_documents_for_subject("computer_science", conn)
    topics = load_subject_practical_items("computer_science", jur_select.value, conn)
    anam_rows = load_anam_media_descriptors(conn)
    audit_rows = load_provenance_audit_trail("stem_computer_science_infographics", conn)
    chosen = topics[0]
    hickman_anam = next((r for r in anam_rows if "hickman" in str(r.get("anam_id", "")).lower()), anam_rows[0])

    mo.vstack(
        [
            mo.md(f"## 1. Official Indexed CS Documents (`{len(docs)}`) & Extracted ALT / Learning-Graph Infographics (`{len(topics)}`)"),
            mo.ui.table(pd.DataFrame(docs), page_size=5),
            mo.ui.table(pd.DataFrame(topics), page_size=6),
            mo.md("## 2. Source Syllabus Page BBox vs. Generated PRIMM / Taxonomy Infographic"),
            mo.hstack(
                [
                    mo.Html(render_pdf_page_preview_html(chosen)),
                    mo.Html(render_workbench_diagram_svg(chosen, hickman_anam, use_vernacular=bool(ga_toggle.value))),
                ],
                widths=[1, 1],
                gap=1.5,
            ),
            mo.md("## 3. DuckLake 1.1 Provenance History"),
            mo.ui.table(pd.DataFrame(audit_rows), page_size=4),
        ]
    )
    return chosen, docs, topics


if __name__ == "__main__":
    from notebooks._shared.marimo_patterns import cli_argparser_biep, cli_main_if_argv

    def _cli_main(argv=None):
        import json

        parser = cli_argparser_biep("notebooks_lc_computer_science.py")
        args = parser.parse_args(argv)
        from notebooks._shared.subject_notebook_engine import (
            load_official_documents_for_subject,
            load_subject_practical_items,
        )

        docs = load_official_documents_for_subject("computer_science")
        topics = load_subject_practical_items("computer_science", "IE")
        payload = {
            "notebook": "notebooks/lc/computer_science.py",
            "milestone": args.milestone,
            "official_doc_count": len(docs),
            "infographic_spec_count": len(topics),
            "status": "ok",
        }
        print(json.dumps(payload, indent=2) if args.output == "json" else str(payload))
        return 0

    cli_main_if_argv(_cli_main, app)
