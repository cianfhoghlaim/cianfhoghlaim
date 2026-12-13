# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "marimo>=0.13.0",
#   "duckdb>=1.5.5",
#   "ibis-framework[duckdb]>=9.0.0",
#   "pandas>=2.2.0",
#   "Pillow>=10.4.0",
# ]
# ///
"""Priority #1 Single-Screen Developer Workbench: Official Syllabus PDF -> STEM Experiments -> Apparatus/Infographic Diagrams + Media-Intel ANAM -> Tuatha Chamber.

Run interactively:
    uv run marimo edit notebooks/42_tuatha_syllabus_to_game_workbench.py
Run CLI smoke check:
    uv run python notebooks/42_tuatha_syllabus_to_game_workbench.py --subject chemistry --jurisdiction IE --output json
"""
import marimo

__generated_with = "0.14.10"
app = marimo.App(width="full", app_title="Tuatha Syllabus-to-Game Developer Workbench")


@app.cell
def _setup():
    import json
    import marimo as mo
    import pandas as pd

    from notebooks._shared.db import connect_md
    from notebooks._shared.subject_notebook_engine import (
        JURISDICTION_VERNACULAR_MAP,
        check_local_unsloth_status,
        grade_chamber_attempt,
        load_anam_media_descriptors,
        load_official_documents_for_subject,
        load_provenance_audit_trail,
        load_subject_practical_items,
        render_pdf_page_preview_html,
        render_workbench_diagram_svg,
    )

    conn = connect_md()
    ai_status = check_local_unsloth_status()
    return (
        JURISDICTION_VERNACULAR_MAP,
        ai_status,
        connect_md,
        conn,
        grade_chamber_attempt,
        json,
        load_anam_media_descriptors,
        load_official_documents_for_subject,
        load_provenance_audit_trail,
        load_subject_practical_items,
        mo,
        pd,
        render_pdf_page_preview_html,
        render_workbench_diagram_svg,
    )


@app.cell
def _controls(JURISDICTION_VERNACULAR_MAP, ai_status, conn, load_anam_media_descriptors, mo):
    jur_dropdown = mo.ui.dropdown(
        options={f"{k} — {v['name']}": k for k, v in JURISDICTION_VERNACULAR_MAP.items()},
        value="IE — Republic of Ireland (NCCA / SEC)",
        label="Jurisdiction",
    )
    subject_dropdown = mo.ui.dropdown(
        options={
            "Chemistry (Mandatory Experiments & Apparatus)": "chemistry",
            "Mathematics (Calculus / Theorems & Handwriting Rubric)": "mathematics",
            "Computer Science (ALTs & Architecture Infographics)": "computer_science",
        },
        value="Chemistry (Mandatory Experiments & Apparatus)",
        label="Syllabus Subject",
    )
    anam_rows = load_anam_media_descriptors(conn)
    anam_options = {
        f"{r.get('franchise', r.get('source', 'Media'))} -> {r.get('celtic_deity', 'Brigid')} ({r.get('formation_state', 'Swarm')})": idx
        for idx, r in enumerate(anam_rows)
    }
    first_anam_label = next(iter(anam_options.keys()))
    anam_dropdown = mo.ui.dropdown(
        options=anam_options,
        value=first_anam_label,
        label="Paired Media-Intel -> ANAM Companion",
    )
    vernacular_switch = mo.ui.switch(
        value=True,
        label="Native Celtic Vernacular Mode (+50% ANAM Spirit Bonus)",
    )
    unsloth_badge = "🟢 Unsloth Gemma 4 (:8888) ONLINE" if ai_status["unsloth_8888_listening"] else "🟡 Unsloth (:8888) Offline Cache Mode"
    header = mo.vstack(
        [
            mo.md(
                f"## 🜂 Tuatha Single-Screen Syllabus-to-Game Developer Workbench  \n"
                f"`{unsloth_badge}` · Text: `{ai_status['text_model']}` · Vision: `{ai_status['vision_model']}` · "
                f"Copyright: `CRRA 2000 & S.I. No. 567/2021 (shippable=False)`"
            ),
            mo.hstack([jur_dropdown, subject_dropdown, anam_dropdown, vernacular_switch], justify="start", gap=1.5),
        ]
    )
    header
    return (
        anam_dropdown,
        anam_rows,
        header,
        jur_dropdown,
        subject_dropdown,
        vernacular_switch,
    )


@app.cell
def _item_selector(conn, jur_dropdown, load_subject_practical_items, mo, subject_dropdown):
    items = load_subject_practical_items(subject_dropdown.value, jur_dropdown.value, conn)
    item_map = {
        f"[{row.get('code') or row.get('experiment_number') or row.get('item_id')}] {str(row.get('title_en', ''))[:72]}": idx
        for idx, row in enumerate(items)
    }
    first_item_key = next(iter(item_map.keys()))
    item_picker = mo.ui.dropdown(
        options=item_map,
        value=first_item_key,
        label="Select Extracted Syllabus Practical / Concept",
    )
    student_answer_box = mo.ui.text_area(
        value="Place white tile under conical flask to see meniscus & methyl orange colour endpoint clearly; fill burette jet to remove air bubble.",
        label="Developer Test Answer / Scanned Handwriting HTR Transcript",
        rows=2,
    )
    mo.hstack([item_picker, student_answer_box], widths=[1, 1.4], gap=1.5)
    return item_picker, items, student_answer_box


@app.cell
def _four_pane_workbench(
    JURISDICTION_VERNACULAR_MAP,
    anam_dropdown,
    anam_rows,
    conn,
    grade_chamber_attempt,
    item_picker,
    items,
    json,
    jur_dropdown,
    load_official_documents_for_subject,
    load_provenance_audit_trail,
    mo,
    pd,
    render_pdf_page_preview_html,
    render_workbench_diagram_svg,
    student_answer_box,
    subject_dropdown,
    vernacular_switch,
):
    selected_item = items[int(item_picker.value or 0)]
    selected_anam = anam_rows[int(anam_dropdown.value or 0)]
    use_celtic = bool(vernacular_switch.value)
    jur_code = jur_dropdown.value
    jur_meta = JURISDICTION_VERNACULAR_MAP.get(jur_code, JURISDICTION_VERNACULAR_MAP["IE"])

    # Pane 1: Official Source PDF Page & BBox Viewer
    docs = load_official_documents_for_subject(subject_dropdown.value, conn)
    pdf_html = render_pdf_page_preview_html(selected_item)
    pane_1 = mo.vstack(
        [
            mo.md(f"### 1. Official Syllabus PDF & Page BBox (`{len(docs)}` indexed docs)"),
            mo.Html(pdf_html),
        ]
    )

    # Pane 2: Extracted Syllabus Experiments, Apparatus & DuckLake 1.1 Vis History
    app_raw = selected_item.get("apparatus_json") or selected_item.get("apparatus") or "[]"
    app_list = json.loads(app_raw) if isinstance(app_raw, str) else list(app_raw)
    df_apparatus = pd.DataFrame(app_list) if app_list else pd.DataFrame([{"name_en": "Standard syllabus item"}])
    tbl_map = {
        "chemistry": "stem_chemistry_experiments",
        "mathematics": "stem_mathematics_visuals",
        "computer_science": "stem_computer_science_infographics",
    }
    audit_rows = load_provenance_audit_trail(tbl_map.get(subject_dropdown.value, "stem_chemistry_experiments"), conn)
    df_audit = pd.DataFrame(audit_rows[:5])
    pane_2 = mo.vstack(
        [
            mo.md(
                f"### 2. Extracted DuckLake 1.1 Practicals & Apparatus (`{len(items)}` items)  \n"
                f"**LO Codes:** `{selected_item.get('linked_lo_codes')}` · **Safety:** {selected_item.get('safety_notes', '')}"
            ),
            mo.ui.table(df_apparatus, page_size=5),
            mo.md("**DuckLake 1.1 Snapshot & Hydration Vis History (`ducklake_table_changes`)**"),
            mo.ui.table(df_audit, page_size=3),
        ]
    )

    # Pane 3: Live Equipment SVG / Infographic Renderer + Media-Intel ANAM Companion
    diagram_svg = render_workbench_diagram_svg(selected_item, selected_anam, use_vernacular=use_celtic)
    pane_3 = mo.vstack(
        [
            mo.md("### 3. Generated Equipment / Infographic Diagram & Paired `ANAM` Particle Spec"),
            mo.Html(diagram_svg),
            mo.md(
                f"**ANAM Pairing (`shippable={selected_anam.get('shippable', False)}` · `{selected_anam.get('irish_copyright_basis', 'SI_567_2021_Reg4_TDM_NonExpressive')}`):**  \n"
                f"`{selected_anam.get('companion_or_actor', selected_anam.get('anam_id'))}` → Deity **`{selected_anam.get('celtic_deity')}`** "
                f"(`{selected_anam.get('anam_color_hex')}`, `{selected_anam.get('anam_motion')}`)"
            ),
        ]
    )

    # Pane 4: Interactive Tuatha Chamber, Celtic Bonus & 5-Rung Evidence / Safeguarding Gate
    grading = grade_chamber_attempt(
        selected_item,
        student_answer_box.value,
        jur_code,
        use_celtic,
    )
    q_prompt = (
        selected_item.get("question_vernacular")
        if use_celtic and selected_item.get("question_vernacular")
        else selected_item.get("question_en")
    )
    ev = grading["evidence_ladder"]
    pane_4 = mo.vstack(
        [
            mo.md(
                f"### 4. Tuatha Chamber Preview, `{jur_meta['vernacular_label']}` Bonus & 5-Rung Gate  \n"
                f"**Verified Syllabus Question:** *{q_prompt}*"
            ),
            mo.callout(
                mo.md(
                    f"**Score:** `{grading['score'] * 100:.0f}%` · **Matched Rubric Keys:** `{grading['matched_concepts']}`  \n"
                    f"**ANAM Spirit Awarded:** **`+{grading['earned_anam']} ANAM`** "
                    f"(`{grading['celtic_multiplier']}x` via `{grading['vernacular_applied']}`) · "
                    f"**Sol/ANAM Formation:** `{grading['companion_formation_unlocked']}`"
                ),
                kind="success" if grading["score"] >= 0.5 else "info",
            ),
            mo.accordion(
                {
                    "🔍 5-Rung Evidence Ladder ('Vis History') & School Safeguarding Audit": mo.md(
                        f"- **Rung 1 (Official Document):** [{ev['rung1_official_pdf']}]({ev['rung1_official_pdf']}) (`SHA-256: {ev['rung1_sha256'][:24]}…`)\n"
                        f"- **Rung 2 (PDF Location):** `{ev['rung2_page_and_bbox']}`\n"
                        f"- **Rung 3 (Offline Extraction):** `{ev['rung3_extractor']}`\n"
                        f"- **Rung 4 (RAGAS Faithfulness Gate):** `{ev['rung4_ragas_faithfulness']:.2f}` (Pass threshold `>= 0.85`)\n"
                        f"- **School Safeguarding Policy:** `{ev['safeguarding_policy']}` (Zero-egress HTR, age-appropriate verified syllabus prompt)"
                    )
                }
            ),
        ]
    )

    grid = mo.vstack(
        [
            mo.hstack([pane_1, pane_2], widths=[1, 1.15], gap=1.5),
            mo.hstack([pane_3, pane_4], widths=[1, 1.15], gap=1.5),
        ],
        gap=1.5,
    )
    grid
    return grid, grading, selected_anam, selected_item


if __name__ == "__main__":
    import argparse
    import json as _json
    import sys

    if len(sys.argv) > 1 and sys.argv[1] not in ("run", "edit"):
        parser = argparse.ArgumentParser(prog="42_tuatha_syllabus_to_game_workbench")
        parser.add_argument("--subject", default="chemistry", choices=["chemistry", "mathematics", "computer_science"])
        parser.add_argument("--jurisdiction", default="IE")
        parser.add_argument("--output", default="json", choices=["json", "table"])
        args = parser.parse_args()

        from notebooks._shared.subject_notebook_engine import (
            check_local_unsloth_status,
            grade_chamber_attempt,
            load_anam_media_descriptors,
            load_official_documents_for_subject,
            load_subject_practical_items,
            render_workbench_diagram_svg,
        )

        _docs = load_official_documents_for_subject(args.subject)
        _items = load_subject_practical_items(args.subject, args.jurisdiction)
        _anam = load_anam_media_descriptors()
        _svg = render_workbench_diagram_svg(_items[0], _anam[0], use_vernacular=True)
        _grade = grade_chamber_attempt(_items[0], "meniscus white tile air bubble divide log 3x^2", args.jurisdiction, True)
        payload = {
            "workbench": "notebooks/42_tuatha_syllabus_to_game_workbench.py",
            "subject": args.subject,
            "jurisdiction": args.jurisdiction,
            "ai_status": check_local_unsloth_status(),
            "official_doc_count": len(_docs),
            "practical_item_count": len(_items),
            "anam_descriptor_count": len(_anam),
            "svg_diagram_bytes": len(_svg.encode("utf-8")),
            "sample_grade": _grade,
        }
        print(_json.dumps(payload, indent=2))
        sys.exit(0)
    app.run()
