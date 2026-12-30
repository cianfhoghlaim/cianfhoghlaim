# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Five-Domain Cross-Case Forensics, Standing Split & Safeguarding Engine (`sruth/ciandlithe`).

Populates three strictly local Zone-B tables inside `ciandlithe_private_cases.duckdb`:
  1. `ciandlithe_private.domain_standing_and_claims`
     - Hard standing split for ROI HSE (`CLAIMANT_DIRECT` vs `FAMILY_SIBLING_ADM_2015`)
     - Dual-track split for `eric_case` (`CRIMINAL_HOLD` vs `CIVIL_HARASSMENT_PI` vs `CIVIL_CONTRACT_QUANTUM_MERUIT`)
  2. `ciandlithe_private.domain_contradiction_chains`
     - Longitudinal LENS Needs Assessments (2017-2024) <-> QUB / NUIG breaches
     - Bangor `Castle Park / Castle Court` <-> `13 Belfast Rd` / `56 Dufferin Ave` <-> `NIHE`
  3. `ciandlithe_private.domain_safeguarding_and_limitation_alerts`
     - ROI PIAB s. 3(d) clinical-negligence non-stop-clock alert
     - NIHE Art. 11A/11B 21-day review/appeal & `nihe.pdf` p. 7 Instagram archiving guard
     - `eric_case` Worldwide Freezing Order evidentiary caution & zero-direct-contact warning

Zero external cloud calls; zero auto-submission; zero non-public PII in Git.
"""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from .private_case_engine import DEFAULT_PRIVATE_CASES_DB


def init_five_domain_forensics_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS ciandlithe_private")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.domain_standing_and_claims (
            record_id VARCHAR PRIMARY KEY,
            domain_pillar VARCHAR NOT NULL,
            case_id VARCHAR NOT NULL,
            standing_lane VARCHAR NOT NULL,
            artifact_id VARCHAR,
            sub_category VARCHAR NOT NULL,
            summary VARCHAR NOT NULL,
            recorded_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.domain_contradiction_chains (
            chain_id VARCHAR PRIMARY KEY,
            domain_pillar VARCHAR NOT NULL,
            source_case_id VARCHAR NOT NULL,
            target_case_id VARCHAR NOT NULL,
            basis VARCHAR NOT NULL,
            summary VARCHAR NOT NULL,
            recorded_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.domain_safeguarding_and_limitation_alerts (
            alert_id VARCHAR PRIMARY KEY,
            domain_pillar VARCHAR NOT NULL,
            case_id VARCHAR NOT NULL,
            severity VARCHAR NOT NULL,
            alert_code VARCHAR NOT NULL,
            message VARCHAR NOT NULL,
            recorded_at_utc VARCHAR NOT NULL
        )
        """
    )


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def run_five_domain_forensics(db_path: Path = DEFAULT_PRIVATE_CASES_DB) -> dict[str, Any]:
    """Populate standing lanes, cross-domain chains, and statutory/safeguarding alerts."""
    con = duckdb.connect(str(db_path))
    now_iso = datetime.now(UTC).isoformat()
    try:
        init_five_domain_forensics_schema(con)
        con.execute("DELETE FROM ciandlithe_private.domain_standing_and_claims")
        con.execute("DELETE FROM ciandlithe_private.domain_contradiction_chains")
        con.execute("DELETE FROM ciandlithe_private.domain_safeguarding_and_limitation_alerts")

        standing_count = 0
        has_arts = _table_exists(con, "ciandlithe_private", "case_evidence_artifacts")

        if has_arts:
            # Domain 1: ROI HSE standing split (CLAIMANT_DIRECT vs FAMILY_SIBLING_ADM_2015)
            hse_arts = con.execute(
                "SELECT artifact_id, file_name, sub_folder FROM ciandlithe_private.case_evidence_artifacts "
                "WHERE case_id = 'roi_hse_clinical_negligence_and_family_iatrogenic_harm'"
            ).fetchall()
            for aid, fname, subf in hse_arts:
                low = f"{subf}/{fname}".lower()
                if "brother" in low or "sibling" in low or "2017_2026" in low:
                    lane = "FAMILY_SIBLING_ADM_2015"
                    sub_cat = "family_sibling_misdiagnosis_review"
                    summary = "Requires independent plaintiff standing or ADM Act 2015 capacity/authorisation."
                else:
                    lane = "CLAIMANT_DIRECT"
                    sub_cat = "direct_hse_primary_care_or_sar"
                    summary = "Direct claimant clinical negligence, psychiatric care, GDPR Art. 16 or FOI s. 9 exhibit."
                rid = f"st_{hashlib.sha256(f'hse|{aid}'.encode('utf-8')).hexdigest()[:16]}"
                con.execute(
                    "INSERT INTO ciandlithe_private.domain_standing_and_claims VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    [rid, "medical_malpractice", "roi_hse_clinical_negligence_and_family_iatrogenic_harm", lane, aid, sub_cat, summary, now_iso],
                )
                standing_count += 1

            # Domain 5: eric_case dual-track split (Track B CRIMINAL_HOLD vs Track A2 Verbal Contract)
            eric_arts = con.execute(
                "SELECT artifact_id, file_name, sub_folder FROM ciandlithe_private.case_evidence_artifacts "
                "WHERE case_id = 'eric_employer_breach'"
            ).fetchall()
            for aid, fname, subf in eric_arts:
                low = f"{subf}/{fname}".lower()
                if "evidence_of_verbal_contract_sharing_work" in low or "ethena_dilution" in low:
                    lane = "CIVIL_CONTRACT_QUANTUM_MERUIT"
                    sub_cat = "shared_work_or_dilution_exhibit"
                    summary = "Track A2: Verbal contract, shared work product, or dilution timeline exhibit (6-yr limit)."
                elif any(k in low for k in ("audio", "whatsapp", "telegram", "instagram", "screenshot")):
                    lane = "CRIMINAL_HOLD_AND_HARASSMENT_REVIEW"
                    sub_cat = "messaging_or_audio_exhibit"
                    summary = "Track B (sealed threat review) / Track A1 (London PHA 1997 s. 3 vs Galway NFOAPA/PI)."
                else:
                    lane = "SHARED_FACT"
                    sub_cat = "general_correspondence"
                    summary = "General cross-border Galway/London/Belfast factual exhibit."
                rid = f"st_{hashlib.sha256(f'eric|{aid}'.encode('utf-8')).hexdigest()[:16]}"
                con.execute(
                    "INSERT INTO ciandlithe_private.domain_standing_and_claims VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    [rid, "cross_border_eric_threat_and_contract", "eric_employer_breach", lane, aid, sub_cat, summary, now_iso],
                )
                standing_count += 1

        chains = [
            ("ch_lens_to_nuig", "educational_malpractice", "personal_disability_medical_dossier", "uog_dean_of_students_and_mgo",
             "longitudinal_needs_assessment_2017_2024", "8 LENS Needs Assessments establish prior notice of disability accommodations before QA611/suspension/MGO events."),
            ("ch_lens_to_qub", "educational_malpractice", "personal_disability_medical_dossier", "qub_equality_act_nipso",
             "prior_disability_notice", "Prior disability assessments corroborate SENDO 2005 / DDA 1995 reasonable-adjustment duties at QUB."),
            ("ch_rvh_to_qub", "medical_malpractice", "ni_hsc_rvh_bch_clinical_malpractice", "qub_equality_act_nipso",
             "rvh_bch_qub_statement_contradiction", "BCH/RVH/QUB record-integrity link feeding both HSC clinical oversight and QUB whistleblower chronology."),
            ("ch_castle_to_belfast_rd", "bangor_cluster", "bangor_castle_park_medical_redress", "bangor_13_belfast_road",
             "talem_qualem_and_auxiliary_aid", "Castle Park / Castle Court clinical barriers corroborate auxiliary-aid bedroom speech & seizure exacerbation."),
            ("ch_castle_to_dufferin", "bangor_cluster", "bangor_castle_park_medical_redress", "bangor_56_dufferin_avenue",
             "talem_qualem_and_reflex_epilepsy", "Reflex epilepsy / C-PTSD notice corroborates stalking & noise-harassment regression."),
            ("ch_nihe_to_bangor", "nihe_housing", "belfast_nihe_homelessness_intimidation", "bangor_13_belfast_road",
             "acoustic_55_60_dba_speech_defense", "nihe.pdf acoustic attenuation (55-60 dBA speech / 50-55 dB wall) & EH statutory role apply to Bangor HMO disputes."),
            ("ch_nihe_to_dufferin", "nihe_housing", "belfast_nihe_homelessness_intimidation", "bangor_56_dufferin_avenue",
             "dda_s21d_transfer_adjustments", "NIHE Part II & DDA 1995 s. 21D reasonable adjustments apply to emergency Bangor transfers."),
        ]
        for row in chains:
            con.execute(
                "INSERT INTO ciandlithe_private.domain_contradiction_chains VALUES (?, ?, ?, ?, ?, ?, ?)",
                [*row, now_iso],
            )

        alerts = [
            ("al_hse_piab_exempt", "medical_malpractice", "roi_hse_clinical_negligence_and_family_iatrogenic_harm", "CRITICAL",
             "PIAB_S3D_EXEMPTION_NO_STOP_CLOCK",
             "PIAB Act 2003 s. 3(d): ROI clinical negligence is EXEMPT from PIAB — Form A does NOT pause the 2-year limitation clock. Cooke v Cronin expert report required before issuing Summons."),
            ("al_hse_standing_split", "medical_malpractice", "roi_hse_clinical_negligence_and_family_iatrogenic_harm", "HIGH",
             "STANDING_SPLIT_1A_VS_1B",
             "Keep CLAIMANT_DIRECT claims strictly separate from FAMILY_SIBLING_ADM_2015 (sibling/family 2017-2026) until independent plaintiff standing/ADM Act 2015 authority is confirmed."),
            ("al_qub_nipso_nonstay", "educational_malpractice", "qub_equality_act_nipso", "HIGH",
             "SENDO_6MO_AND_NIPSO_NON_STAY",
             "NIPSO does NOT pause QUB SENDO/DDA 6-month County Court or private-landlord limitation clocks. Never cite Equality Act 2010 on NI claims."),
            ("al_nuig_es1_order84", "educational_malpractice", "uog_dean_of_students_and_mgo", "HIGH",
             "NUIG_ES1_2MO_AND_ORDER84_3MO",
             "Check Form ES.1 (2-mo), WRC (6-mo), High Court Order 84 JR (3-mo), and 2-yr PI deadlines immediately with ROI solicitor."),
            ("al_nihe_21d_review", "nihe_housing", "belfast_nihe_homelessness_intimidation", "HIGH",
             "NIHE_ART11A_11B_21_DAY_CLOCK",
             "Housing (NI) Order 1988 Art. 11A internal review & Art. 11B County Court appeal carry strict 21-day windows; Order 53 JR requires 3-mo promptness."),
            ("al_nihe_ig_archive", "nihe_housing", "belfast_nihe_homelessness_intimidation", "MEDIUM",
             "NIHE_P7_INSTAGRAM_SAFEGUARDING_ARCHIVE",
             "Per nihe.pdf p. 7: keep any HMO/co-resident incident recordings preserved with SHA-256 in private vault and archived OFF public Instagram feeds."),
            ("al_eric_wfo_caution", "cross_border_eric_threat_and_contract", "eric_employer_breach", "HIGH",
             "WFO_EVIDENTIARY_AND_COST_CAUTION",
             "Worldwide Freezing Orders require strict proof of personally owned assets, objective dissipation risk, and cross-undertaking in damages. Prioritise Track B Met/Garda custody preservation and counsel-reviewed Track A1/A2 forum triage."),
            ("al_eric_zero_contact", "cross_border_eric_threat_and_contract", "eric_employer_breach", "CRITICAL",
             "TRACK_B_ZERO_DIRECT_CONTACT_HOLD",
             "Maintain ZERO direct contact with respondent while Met Crime Reference / Garda criminal-hold matters are active; never mix Track B threat exhibits into routine civil Part I discovery."),
        ]
        for row in alerts:
            con.execute(
                "INSERT INTO ciandlithe_private.domain_safeguarding_and_limitation_alerts VALUES (?, ?, ?, ?, ?, ?, ?)",
                [*row, now_iso],
            )

        ig_check = 0
        if _table_exists(con, "ciandlithe_private_instagram", "ig_media_inventory"):
            r = con.execute("SELECT COUNT(*) FROM ciandlithe_private_instagram.ig_media_inventory").fetchone()
            ig_check = int(r[0]) if r else 0

        return {
            "ok": True,
            "standing_rows_written": standing_count,
            "contradiction_chains_written": len(chains),
            "safeguarding_alerts_written": len(alerts),
            "ig_media_preserved_count": ig_check,
            "clearance_zone": "PRIVATE_VAULT",
            "zero_cloud_calls": True,
        }
    finally:
        con.close()


__all__ = [
    "init_five_domain_forensics_schema",
    "run_five_domain_forensics",
]
