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

    from dlt_sources.local.gemini_deep_research import build_two_zone_deep_research_catalog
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


@app.cell
def _(case_picker, mo):
    import json as _json
    import duckdb as _duckdb
    from sruth.ciandlithe.case_studies import DEFAULT_PRIVATE_CASES_DB

    _cid = case_picker.value or "belfast_earlscourt_deposit_lockout_psni"
    _queries = []
    _hits = []
    _stats = None
    if DEFAULT_PRIVATE_CASES_DB.is_file():
        _con = _duckdb.connect(str(DEFAULT_PRIVATE_CASES_DB), read_only=True)
        try:
            _tbls = {
                r[0]
                for r in _con.execute(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'ciandlithe_private'"
                ).fetchall()
            }
            if "case_email_search_queries" in _tbls:
                _queries = [
                    {"Dialect": r[0], "Query": r[1], "Entities": r[2], "CriminalHold": r[3]}
                    for r in _con.execute(
                        "SELECT dialect, query_text, entity_count, includes_criminal_hold_terms FROM ciandlithe_private.case_email_search_queries WHERE case_id = ?",
                        [_cid],
                    ).fetchall()
                ]
            if "email_discovery_hits" in _tbls:
                _hits = [
                    {
                        "Pass": r[0],
                        "Score": r[1],
                        "Status": r[2],
                        "UnseenIncap": r[3],
                        "Date": (r[4] or "")[:10],
                        "From": r[5],
                        "Subject": (r[6] or "")[:60],
                    }
                    for r in _con.execute(
                        "SELECT pass_number, relevance_score, review_status, incapacity_window_unseen_flag, sent_at_iso, from_addr, raw_subject FROM ciandlithe_private.email_discovery_hits WHERE case_id = ? ORDER BY relevance_score DESC LIMIT 50",
                        [_cid],
                    ).fetchall()
                ]
            if "case_statistical_estimates" in _tbls:
                _sr = _con.execute(
                    "SELECT currency, track_id, corroboration_index, timeline_p10_months, timeline_p50_months, timeline_p90_months, quantum_p10, quantum_p50, quantum_p90, nipso_non_stay_warning FROM ciandlithe_private.case_statistical_estimates WHERE case_id = ?",
                    [_cid],
                ).fetchone()
                if _sr:
                    _stats = {
                        "Currency": _sr[0],
                        "Track": _sr[1],
                        "Corroboration": _sr[2],
                        "Timeline (P10/P50/P90 mo)": f"{_sr[3]} / {_sr[4]} / {_sr[5]}",
                        "Quantum (P10/P50/P90)": f"{_sr[0]} {_sr[6]:,.0f} / {_sr[7]:,.0f} / {_sr[8]:,.0f}",
                        "NIPSO Non-Stay Warning": bool(_sr[9]),
                    }
        finally:
            _con.close()

    mo.vstack(
        [
            mo.md("## Email Evidence Discovery Loop & Statistical Case Estimates"),
            mo.md(f"**Statistical Estimate (`reference_only=True`):** `{_json.dumps(_stats)}`") if _stats else mo.md("_Run `vault_cli --stage case-stats` to populate statistical estimates._"),
            mo.md("### Compiled Multi-Provider Search Queries"),
            mo.ui.table(_queries) if _queries else mo.md("_Run `vault_cli --stage extract-lexicon` to compile Gmail / Outlook KQL / FTS queries._"),
            mo.md("### Discovered Email Hits (Pass-Expanded)"),
            mo.ui.table(_hits) if _hits else mo.md("_Run `vault_cli --stage discover-emails` to discover matching emails._"),
        ]
    )
    return


if __name__ == "__main__":
    app.run()
