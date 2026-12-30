# /// script
# requires-python = ">=3.12"
# dependencies = ["marimo>=0.14.0", "duckdb>=1.4.0", "pandas>=2.2.0"]
# ///
"""Marimo 05 — Five-Domain Priority Command Center & 8-Section Proceeding Plan Viewer.

Zero-egress read-only analytical dashboard over `stedding/dlithe_vault/ciandlithe_private_cases.duckdb`
and `stedding/dlithe_vault/representation_packs/domains/`.

Launch locally:
  uv run marimo run --port 2718 sruth/ciandlithe/notebooks/05_five_domain_malpractice_bangor_nihe_eric_command.py
"""
from __future__ import annotations

import marimo

app = marimo.App(width="full", app_title="CIANDLITHE · 5-Domain Command & Proceeding Plans")


@app.cell
def _():
    import os
    from pathlib import Path
    import duckdb
    import marimo as mo

    stedding_root = Path(os.environ.get("CIANFHOGHLAIM_STEDDING_ROOT", "/Users/cianmacandeisigh/dev/stedding"))
    vault_root = stedding_root / "dlithe_vault"
    db_path = vault_root / "ciandlithe_private_cases.duckdb"
    domains_dir = vault_root / "representation_packs" / "domains"
    con = duckdb.connect(str(db_path), read_only=True) if db_path.is_file() else None

    dossier_options = {
        "00 · Executive Roadmap (All 5 Domains)": "FIVE-DOMAIN-EXECUTIVE-PRIORITY-ROADMAP.md",
        "01 · Medical Malpractice (HSE ROI 1A/1B + NI HSC)": "01_MEDICAL_MALPRACTICE_HSE_AND_NI_HSC_DOSSIER.md",
        "02 · Educational Malpractice (QUB + NUIG / UoG)": "02_EDUCATIONAL_MALPRACTICE_QUB_AND_NUIG_DOSSIER.md",
        "03 · Bangor Cluster (Castle Park / Castle Court, 13 Belfast Rd, 56 Dufferin Ave)": "03_BANGOR_CASTLE_COURT_13_BELFAST_RD_56_DUFFERIN_DOSSIER.md",
        "04 · NIHE Homelessness, Licensee Defense & DDA s. 21D": "04_NIHE_HOMELESSNESS_LICENSEE_AND_DDA_S21D_DOSSIER.md",
        "05 · Cross-Border eric_case (Galway / London / Belfast Dual-Track)": "05_ERIC_CASE_GALWAY_LONDON_BELFAST_DUAL_TRACK_DOSSIER.md",
    }
    domain_picker = mo.ui.dropdown(
        options=dossier_options,
        value="03 · Bangor Cluster (Castle Park / Castle Court, 13 Belfast Rd, 56 Dufferin Ave)",
        label="Select Domain Proceeding Plan",
    )
    span_query = mo.ui.text(value="epilepsy", label="Full-Text Vault Span Search")

    mo.md(
        "# CIANDLITHE — Five-Domain Priority Command & Proceeding Plans (Phase 11)\n"
        f"**Zero-Egress Zone-B `PRIVATE_VAULT`** | DuckDB: `{db_path}` | Connected: `{con is not None}`"
    )
    return con, domain_picker, domains_dir, mo, span_query


@app.cell
def _(con, mo):
    if con is None:
        mo.stop(True, mo.md("Database not found — run `vault_cli --stage intake` first."))
    footprint_df = con.execute(
        """
        SELECT c.case_id, c.jurisdiction, c.artifact_count, c.email_turn_count,
               COALESCE(sp.span_cnt, 0) AS extracted_spans,
               COALESCE(s.track_id, 'pending') AS track_id,
               COALESCE(s.currency, '-') AS currency
        FROM ciandlithe_private.case_studies_catalog c
        LEFT JOIN (
            SELECT case_id, COUNT(*) AS span_cnt
            FROM ciandlithe_private.case_multimodal_spans
            WHERE length(trim(text_content)) > 0
            GROUP BY case_id
        ) sp USING (case_id)
        LEFT JOIN ciandlithe_private.case_statistical_estimates s USING (case_id)
        WHERE c.case_id IN (
            'roi_hse_clinical_negligence_and_family_iatrogenic_harm',
            'ni_hsc_rvh_bch_clinical_malpractice',
            'bangor_castle_park_medical_redress',
            'bangor_13_belfast_road',
            'bangor_56_dufferin_avenue',
            'bangor_shared_tenancy_and_council',
            'belfast_nihe_homelessness_intimidation',
            'belfast_earlscourt_deposit_lockout_psni',
            'qub_equality_act_nipso',
            'uog_dean_of_students_and_mgo',
            'eric_employer_breach'
        )
        ORDER BY extracted_spans DESC, c.artifact_count DESC
        """
    ).df()
    alerts_df = con.execute(
        """
        SELECT severity, domain_pillar, case_id, alert_code, message
        FROM ciandlithe_private.domain_safeguarding_and_limitation_alerts
        ORDER BY severity, domain_pillar, alert_code
        """
    ).df()
    mo.vstack(
        [
            mo.md("## 1. Five-Domain Canonical Footprint & Span Coverage"),
            mo.ui.table(footprint_df),
            mo.md("## 2. Active Statutory, Standing & Safeguarding Alerts"),
            mo.ui.table(alerts_df),
        ]
    )
    return alerts_df, footprint_df


@app.cell
def _(con, mo, span_query):
    term = f"%{(span_query.value or '').strip()}%"
    spans_df = con.execute(
        """
        SELECT s.case_id, COALESCE(a.file_name, s.artifact_id) AS file_name,
               s.modality, s.page_number, s.extraction_backend,
               LEFT(s.text_content, 240) AS excerpt
        FROM ciandlithe_private.case_multimodal_spans s
        LEFT JOIN ciandlithe_private.case_evidence_artifacts a USING (artifact_id)
        WHERE s.text_content ILIKE ?
        ORDER BY s.case_id, file_name, s.page_number
        LIMIT 100
        """,
        [term],
    ).df()
    av_df = con.execute(
        """
        SELECT case_id, sub_folder, file_name, duration_seconds, codec_name,
               inferred_date_iso, track_isolation, LEFT(sha256, 12) AS sha12
        FROM ciandlithe_private.case_av_forensic_inventory
        ORDER BY case_id, inferred_date_iso NULLS LAST, file_name
        LIMIT 100
        """
    ).df()
    mo.vstack(
        [
            mo.md("## 3. Full-Text Vault Span Explorer & `ffprobe` AV Custody Inventory"),
            span_query,
            mo.ui.table(spans_df),
            mo.md("### Audio / Voice-Note & Video Custody Inventory"),
            mo.ui.table(av_df),
        ]
    )
    return av_df, spans_df


@app.cell
def _(domain_picker, domains_dir, mo):
    target_path = domains_dir / str(domain_picker.value)
    content = (
        target_path.read_text(encoding="utf-8", errors="replace")
        if target_path.is_file()
        else f"*Dossier file not found at `{target_path}` — run `vault_cli --stage build-domain-dossiers`.*"
    )
    mo.vstack(
        [
            mo.md("## 4. Deep 8-Section Domain Proceeding Plan Viewer"),
            domain_picker,
            mo.md(content),
        ]
    )
    return content, target_path


if __name__ == "__main__":
    app.run()
