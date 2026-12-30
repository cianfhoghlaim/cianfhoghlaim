# /// script
# requires-python = ">=3.12"
# dependencies = ["marimo>=0.14.0", "duckdb>=1.4.0", "pandas>=2.2.0"]
# ///
"""Marimo 05 — Five-Domain Command Dashboard (`HSE`, `QUB`/`NUIG`, Bangor, `NIHE`, `eric_case`).

Zero-egress read-only analytical dashboard over `stedding/dlithe_vault/ciandlithe_private_cases.duckdb`.
Launch locally:
  uv run marimo run --port 2718 sruth/ciandlithe/notebooks/05_five_domain_malpractice_bangor_nihe_eric_command.py
"""
from __future__ import annotations

import marimo

app = marimo.App(width="full", app_title="CIANDLITHE · 5-Domain Priority Command")


@app.cell
def _():
    import os
    from pathlib import Path
    import duckdb
    import marimo as mo

    stedding_root = Path(os.environ.get("CIANFHOGHLAIM_STEDDING_ROOT", "/Users/cianmacandeisigh/dev/stedding"))
    db_path = stedding_root / "dlithe_vault" / "ciandlithe_private_cases.duckdb"
    con = duckdb.connect(str(db_path), read_only=True) if db_path.is_file() else None
    mo.md(
        "# CIANDLITHE — Five-Domain Priority Command Dashboard\n"
        f"**Zero-Egress Zone-B `PRIVATE_VAULT`** | DuckDB: `{db_path}` | Connected: `{con is not None}`\n\n"
        "Domains: **1) Medical Malpractice (HSE 1A/1B + NI HSC)** · **2) Education (QUB + NUIG)** · "
        "**3) Bangor (Castle Park / Castle Court, 13 Belfast Rd, 56 Dufferin Ave)** · "
        "**4) NIHE (`nihe.pdf`, Art. 11A/11B, DDA s.21D)** · **5) `eric_case` (Galway / London / Belfast Dual-Track)**"
    )
    return con, mo


@app.cell
def _(con, mo):
    if con is None:
        mo.stop(True, mo.md("Database not found — run `vault_cli --stage intake` first."))
    catalog_df = con.execute(
        """
        SELECT c.case_id, c.jurisdiction, c.artifact_count, c.email_turn_count,
               COALESCE(s.track_id, 'pending') AS track_id,
               COALESCE(s.currency, '-') AS currency,
               COALESCE(s.corroboration_index, 0.0) AS corrob_idx
        FROM ciandlithe_private.case_studies_catalog c
        LEFT JOIN ciandlithe_private.case_statistical_estimates s USING (case_id)
        WHERE c.case_id IN (
            'roi_hse_clinical_negligence_and_family_iatrogenic_harm',
            'ni_hsc_rvh_bch_clinical_malpractice',
            'bangor_castle_park_medical_redress',
            'bangor_13_belfast_road',
            'bangor_56_dufferin_avenue',
            'bangor_shared_tenancy_and_council',
            'belfast_nihe_homelessness_intimidation',
            'qub_equality_act_nipso',
            'uog_dean_of_students_and_mgo',
            'eric_employer_breach'
        )
        ORDER BY c.artifact_count DESC
        """
    ).df()
    mo.vstack([mo.md("## 5-Domain Canonical Case Footprint"), mo.ui.table(catalog_df)])
    return (catalog_df,)


@app.cell
def _(con, mo):
    alerts_df = con.execute(
        """
        SELECT severity, domain_pillar, case_id, alert_code, message
        FROM ciandlithe_private.domain_safeguarding_and_limitation_alerts
        ORDER BY severity, domain_pillar, alert_code
        """
    ).df()
    mo.vstack([mo.md("## Safeguarding, Standing & Limitation Alert Board"), mo.ui.table(alerts_df)])
    return (alerts_df,)


@app.cell
def _(con, mo):
    msg_df = con.execute(
        """
        SELECT platform, track_isolation, safety_hold, COUNT(*) AS message_count
        FROM ciandlithe_private.case_messaging_chronology
        GROUP BY platform, track_isolation, safety_hold
        ORDER BY message_count DESC
        """
    ).df()
    mo.vstack([mo.md("## `eric_case` Dual-Track Messaging Chronology Rollup"), mo.ui.table(msg_df)])
    return (msg_df,)


if __name__ == "__main__":
    app.run()
