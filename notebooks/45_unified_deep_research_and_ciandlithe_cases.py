# /// script
# requires-python = ">=3.12"
# dependencies = ["marimo", "duckdb>=1.5.5", "pymupdf"]
# ///
import marimo

__generated_with = "0.19.0"
app = marimo.App(
    width="full",
    app_title="Unified Two-Zone Deep Research & Ciandlithe Private Case Chronology",
)


@app.cell
def _():
    import marimo as mo

    from dlt_sources.raw_files.gemini_deep_research import build_two_zone_deep_research_catalog
    from sruth.ciandlithe.case_studies import get_private_case_detail, list_private_case_studies

    return build_two_zone_deep_research_catalog, get_private_case_detail, list_private_case_studies, mo


@app.cell
def _(build_two_zone_deep_research_catalog, list_private_case_studies, mo):
    dr_cat = build_two_zone_deep_research_catalog(extract_public_excerpts=False)
    cases_res = list_private_case_studies()
    case_options = {c["title"]: c["case_id"] for c in cases_res["cases"]}
    case_picker = mo.ui.dropdown(
        options=case_options,
        value=next(iter(case_options.keys()), ""),
        label="Zone-B Private Case Study (Air-Gapped Local Vault)",
    )
    mo.vstack(
        [
            mo.md(
                f"""
                # Unified Modality-First Deep Research & Ciandlithe Private Case Chronology

                - **Zone A (`PUBLIC` Gemini Deep Research)**: `{dr_cat['public_count']}` general thematic reports safe for OCI/Cloudflare
                - **Zone B (`PRIVATE_VAULT` Deep Research)**: `{dr_cat['private_vault_count']}` personal/vault reports (strictly local)
                - **Private Case Studies Indexed**: `{cases_res['total_cases']}` cases in `stedding/dlithe_vault/ciandlithe_private_cases.duckdb`
                """
            ),
            case_picker,
        ]
    )
    return case_picker, cases_res, dr_cat


@app.cell
def _(case_picker, get_private_case_detail, mo):
    detail = get_private_case_detail(case_id=case_picker.value or "uog_dean_of_students_and_mgo")
    turns = detail.get("email_chronology", [])[:60]
    dr_links = detail.get("deep_research_links", [])[:25]
    mo.vstack(
        [
            mo.md(f"## {detail['case']['title']}"),
            mo.md(detail["case"]["summary"]),
            mo.md(f"### Reconstructed Chronological Email Turns ({len(detail.get('email_chronology', []))} total)"),
            mo.ui.table(
                [
                    {
                        "Date": (t["sent_at_iso"] or t["sent_at_raw"] or "Undated")[:16],
                        "Exhibit": t["source_file_name"],
                        "Sender": t["sender"][:50],
                        "Subject": t["thread_subject_norm"][:60],
                        "Refs": ", ".join(t["case_references"]),
                    }
                    for t in turns
                ]
            ),
            mo.md(f"### Linked Gemini Deep Research ({len(dr_links)} shown)"),
            mo.ui.table(
                [
                    {
                        "Title": d["research_title"],
                        "Origin": d["source_origin"],
                        "Topic": d["topic_folder"],
                        "Score": d["relevance_score"],
                    }
                    for d in dr_links
                ]
            ),
        ]
    )
    return detail, dr_links, turns


if __name__ == "__main__":
    app.run()
