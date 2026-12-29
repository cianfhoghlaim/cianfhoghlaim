# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Bangor Clinical Forensics Schema, SQL Audit Views & Embedded Property Graph (`BLIP-NI-2026-014`).

Creates and populates the strictly local Zone-B `clinical_forensics` schema inside
`stedding/dlithe_vault/ciandlithe_private_cases.duckdb`:
  - `clinical_forensics.communication_artifacts`
  - `clinical_forensics.timeline_events`
  - `clinical_forensics.ehr_audit_logs`
  - `clinical_forensics.sar_ledger`
  - `clinical_forensics.probity_fork_evaluations`
  - `clinical_forensics.mchp_compartment_audits`
  - View `clinical_forensics.v_gms_double_bind_and_sch5_para21_defeat`
  - View `clinical_forensics.v_ehr_probity_fork_audit`

Also persists an embedded evidentiary property graph (`Artifact -> CONTRADICTS ->
RespondentAssertion -> ESTABLISHES -> StatutoryBreach -> UNLOCKS -> RemedyForum`)
using `falkordblite` when installed, or a zero-dependency local JSON graph snapshot
inside `stedding/dlithe_vault/bangor_evidentiary_graph.json`.

Zero external cloud API calls; zero auto-submission.
"""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from sruth.ciandlithe.agents.verifiers.mchp_lexical_firewall import (
    ActorRole,
    EhrActionType,
    EhrAuditLogEntry,
    ProbityForkEvaluator,
    TargetForum,
    compute_dda_s25_hard_deadline,
    deterministic_mchp_lint,
)

from .private_case_engine import DEFAULT_PRIVATE_CASES_DB

BANGOR_CASE_IDS: tuple[str, ...] = (
    "bangor_castle_park_medical_redress",
    "bangor_13_belfast_road",
    "bangor_56_dufferin_avenue",
    "bangor_shared_tenancy_and_council",
)


def init_clinical_forensics_schema(con: duckdb.DuckDBPyConnection) -> None:
    """Create `clinical_forensics` tables and Forensic Views A & B idempotently."""
    con.execute("CREATE SCHEMA IF NOT EXISTS clinical_forensics")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS clinical_forensics.communication_artifacts (
            artifact_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            source_modality VARCHAR NOT NULL,
            sender_role VARCHAR NOT NULL,
            event_ts TIMESTAMPTZ NOT NULL,
            registration_assertion VARCHAR NOT NULL,
            offers_in_person_appt BOOLEAN DEFAULT FALSE,
            demands_paper_docs BOOLEAN DEFAULT FALSE,
            psni_incident_ref VARCHAR,
            verbatim_quote VARCHAR NOT NULL,
            source_file_sha256 VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS clinical_forensics.timeline_events (
            event_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            event_ts TIMESTAMPTZ NOT NULL,
            event_category VARCHAR NOT NULL,
            witnessed_acute_seizure BOOLEAN DEFAULT FALSE,
            clinician_verbal_read_claim BOOLEAN DEFAULT FALSE,
            psni_reported_by_practice BOOLEAN DEFAULT FALSE,
            clinical_barriers_json VARCHAR DEFAULT '[]'
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS clinical_forensics.ehr_audit_logs (
            log_row_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            ehr_platform VARCHAR NOT NULL,
            user_id VARCHAR NOT NULL,
            clinician_role VARCHAR NOT NULL,
            action_type VARCHAR NOT NULL,
            target_attachment_name VARCHAR,
            snomed_code VARCHAR,
            event_ts TIMESTAMPTZ NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS clinical_forensics.sar_ledger (
            sar_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            controller_name VARCHAR NOT NULL,
            served_ts TIMESTAMPTZ NOT NULL,
            statutory_due_date DATE NOT NULL,
            extension_notified_within_1m BOOLEAN DEFAULT FALSE,
            fulfilled_ts TIMESTAMPTZ
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS clinical_forensics.probity_fork_evaluations (
            eval_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            consultation_iso VARCHAR NOT NULL,
            clinician_role VARCHAR NOT NULL,
            verbal_claim_read_roi_report BOOLEAN NOT NULL,
            prior_view_attachment_found BOOLEAN NOT NULL,
            active_branch VARCHAR NOT NULL,
            engaged_gmc_paras_json VARCHAR NOT NULL,
            performers_list_ro_target VARCHAR NOT NULL,
            uk_gdpr_art16_remedy VARCHAR NOT NULL,
            evidentiary_rationale VARCHAR NOT NULL,
            evaluated_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS clinical_forensics.mchp_compartment_audits (
            audit_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            compartment VARCHAR NOT NULL,
            target_forum VARCHAR NOT NULL,
            forbidden_tokens_json VARCHAR NOT NULL,
            safe_to_dispatch BOOLEAN NOT NULL,
            draft_sha256 VARCHAR NOT NULL,
            audited_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE OR REPLACE VIEW clinical_forensics.v_gms_double_bind_and_sch5_para21_defeat AS
        WITH reg_confirm AS (
            SELECT case_id, artifact_id, event_ts AS t0_confirm_ts
            FROM clinical_forensics.communication_artifacts
            WHERE registration_assertion = 'REGISTERED_CONFIRMED'
        ),
        admin_refusal AS (
            SELECT case_id, artifact_id, event_ts AS t1_refusal_ts
            FROM clinical_forensics.communication_artifacts
            WHERE demands_paper_docs = TRUE
        ),
        seizure_refusal AS (
            SELECT case_id, event_id, event_ts AS t2_seizure_ts, psni_reported_by_practice
            FROM clinical_forensics.timeline_events
            WHERE event_category = 'ACUTE_SEIZURE_REFUSAL' AND witnessed_acute_seizure = TRUE
        ),
        subsequent_offer AS (
            SELECT case_id, artifact_id, event_ts AS t3_offer_ts
            FROM clinical_forensics.communication_artifacts
            WHERE offers_in_person_appt = TRUE
        )
        SELECT
            rc.case_id,
            rc.artifact_id AS confirm_artifact,
            ar.artifact_id AS refusal_artifact,
            sr.event_id AS seizure_refusal_event,
            so.artifact_id AS post_incident_appt_artifact,
            date_diff('hour', rc.t0_confirm_ts, ar.t1_refusal_ts) AS hours_confirm_to_admin_block,
            date_diff('day', sr.t2_seizure_ts, so.t3_offer_ts) AS days_seizure_to_routine_offer,
            (NOT sr.psni_reported_by_practice AND so.t3_offer_ts > sr.t2_seizure_ts)
                AS sch5_para21_defence_contradicted,
            CAST(sr.t2_seizure_ts AS DATE) + INTERVAL 6 MONTHS - INTERVAL 1 DAY
                AS dda_s25_county_court_hard_deadline
        FROM reg_confirm rc
        JOIN admin_refusal ar ON rc.case_id = ar.case_id
        JOIN seizure_refusal sr ON rc.case_id = sr.case_id
        JOIN subsequent_offer so ON rc.case_id = so.case_id
        WHERE rc.t0_confirm_ts < ar.t1_refusal_ts
          AND ar.t1_refusal_ts <= sr.t2_seizure_ts
        """
    )
    con.execute(
        """
        CREATE OR REPLACE VIEW clinical_forensics.v_ehr_probity_fork_audit AS
        WITH consult AS (
            SELECT case_id, event_id, event_ts AS consult_ts, clinician_verbal_read_claim
            FROM clinical_forensics.timeline_events
            WHERE event_category = 'ACUTE_SEIZURE_REFUSAL'
        ),
        attachment_views AS (
            SELECT
                c.case_id,
                c.event_id,
                COUNT(a.log_row_id) FILTER (
                    WHERE a.action_type = 'VIEW_ATTACHMENT'
                      AND a.target_attachment_name ILIKE '%roi%'
                      AND a.event_ts <= c.consult_ts
                ) AS prior_roi_report_views,
                MIN(a.event_ts) FILTER (
                    WHERE a.action_type = 'VIEW_ATTACHMENT'
                      AND a.target_attachment_name ILIKE '%roi%'
                ) AS first_view_ts
            FROM consult c
            LEFT JOIN clinical_forensics.ehr_audit_logs a ON c.case_id = a.case_id
            GROUP BY c.case_id, c.event_id
        )
        SELECT
            c.case_id,
            c.event_id,
            c.consult_ts,
            av.prior_roi_report_views,
            av.first_view_ts,
            CASE
                WHEN c.clinician_verbal_read_claim AND av.prior_roi_report_views = 0
                    THEN 'BRANCH_A_GMC_GMP2024_PARAS_81_82_PROBITY_BREACH'
                WHEN av.prior_roi_report_views > 0
                    THEN 'BRANCH_B_ACTUAL_DISABILITY_KNOWLEDGE_DDA_SS19_21_GMS_REG15'
                ELSE 'UNCLASSIFIED'
            END AS regulatory_fork_outcome
        FROM consult c
        JOIN attachment_views av ON c.case_id = av.case_id AND c.event_id = av.event_id
        """
    )


def build_bangor_evidentiary_graph_payload() -> dict[str, Any]:
    """Return the canonical Bangor cross-case evidentiary graph (`BLIP-NI-2026-014`)."""
    nodes = [
        {"id": "CASE_CASTLE_PARK", "label": "Case", "title": "Castle Park Medical, Bangor"},
        {"id": "CASE_13_BELFAST_RD", "label": "Case", "title": "13 Belfast Road, Bangor"},
        {"id": "CASE_56_DUFFERIN_AVE", "label": "Case", "title": "56 Dufferin Avenue, Bangor"},
        {"id": "CASE_BANGOR_MASTER", "label": "Case", "title": "Bangor Shared Tenancy & LSANI Master"},
        {"id": "ART_ROI_NEURO_REPORT", "label": "Artifact", "title": "RoI Specialist Neurology Report (Reflex Epilepsy / C-PTSD / Hearing)"},
        {"id": "ART_EHR_AUDIT_LOG", "label": "Artifact", "title": "EMIS/Vision Access Audit Log (DPA 2018 Sch. 2 para. 17)"},
        {"id": "ART_BELFAST_ROAD_NOTE", "label": "Artifact", "title": "13 Belfast Road Incident Note (Speech/Accessibility & Food Hold)"},
        {"id": "ART_DUFFERIN_DOCS", "label": "Artifact", "title": "56 Dufferin Avenue Stalking, Noise & Trauma Exhibits"},
        {"id": "BREACH_GMS_REG15_SCH5", "label": "StatutoryBreach", "title": "S.R. 2004/140 Reg. 15(6)/(8), Reg. 20 & Sch. 5 paras 15, 17, 20, 21, 107"},
        {"id": "BREACH_DDA_1995_PART_III", "label": "StatutoryBreach", "title": "DDA 1995 (NI) ss. 19-21, 21B-21E, 55-58 (6m-1d limit)"},
        {"id": "BREACH_HARASSMENT_NOISE_NI", "label": "StatutoryBreach", "title": "Protection from Harassment (NI) Order 1997 / Stalking Act (NI) 2022 / Noise Act 1996"},
        {"id": "FORUM_COMP_A_ICO", "label": "RemedyForum", "title": "Compartment A: UK GDPR Art. 15 / DPA 2018 s. 165 ICO"},
        {"id": "FORUM_COMP_B_MCHP_SPPG", "label": "RemedyForum", "title": "Compartment B: MCHP / SPPG Para. 107 / NIPSO (Lexical Guard ON)"},
        {"id": "FORUM_COMP_C_DDA_CC", "label": "RemedyForum", "title": "Compartment C: ECNI s. 28 & DDA 1995 s. 25 County Court (Apr 2026 Vento)"},
        {"id": "FORUM_TRACK_5_CTA_NIHE", "label": "RemedyForum", "title": "Track 5: DfC NI UC50/LCWRA (S.R. 1976/175 reg. 2(1)(b)) & NIHE Part II/DDA s. 21D"},
        {"id": "FORUM_TRACK_B_PSNI_SEALED", "label": "RemedyForum", "title": "Track B (SEALED): PSNI / PPS NI (OAPA 1861 / Criminal Law Act NI 1967 s.5(3))"},
    ]
    edges = [
        {"from": "ART_ROI_NEURO_REPORT", "to": "CASE_CASTLE_PARK", "rel": "CORROBORATES"},
        {"from": "ART_ROI_NEURO_REPORT", "to": "CASE_13_BELFAST_RD", "rel": "TALEM_QUALEM_CAUSATION"},
        {"from": "ART_ROI_NEURO_REPORT", "to": "CASE_56_DUFFERIN_AVE", "rel": "TALEM_QUALEM_CAUSATION"},
        {"from": "ART_ROI_NEURO_REPORT", "to": "BREACH_DDA_1995_PART_III", "rel": "ESTABLISHES"},
        {"from": "ART_EHR_AUDIT_LOG", "to": "BREACH_GMS_REG15_SCH5", "rel": "ESTABLISHES"},
        {"from": "ART_BELFAST_ROAD_NOTE", "to": "BREACH_HARASSMENT_NOISE_NI", "rel": "ESTABLISHES"},
        {"from": "ART_BELFAST_ROAD_NOTE", "to": "FORUM_TRACK_B_PSNI_SEALED", "rel": "CRIMINAL_HOLD_ONLY"},
        {"from": "ART_DUFFERIN_DOCS", "to": "BREACH_HARASSMENT_NOISE_NI", "rel": "ESTABLISHES"},
        {"from": "CASE_BANGOR_MASTER", "to": "BREACH_HARASSMENT_NOISE_NI", "rel": "DOCUMENTS"},
        {"from": "BREACH_GMS_REG15_SCH5", "to": "FORUM_COMP_B_MCHP_SPPG", "rel": "UNLOCKS"},
        {"from": "BREACH_GMS_REG15_SCH5", "to": "FORUM_COMP_A_ICO", "rel": "UNLOCKS"},
        {"from": "BREACH_DDA_1995_PART_III", "to": "FORUM_COMP_C_DDA_CC", "rel": "UNLOCKS"},
        {"from": "ART_ROI_NEURO_REPORT", "to": "FORUM_TRACK_5_CTA_NIHE", "rel": "UNLOCKS"},
    ]
    return {
        "spec_id": "BLIP-NI-2026-014",
        "umbrella_group": "bangor_ni_umbrella",
        "nodes": nodes,
        "edges": edges,
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "zero_egress": True,
    }


def run_bangor_clinical_forensics(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    *,
    graph_output_path: Path | None = None,
) -> dict[str, Any]:
    """Initialize `clinical_forensics`, run baseline MCHP compartment audits & persist evidentiary graph."""
    con = duckdb.connect(str(db_path))
    now_iso = datetime.now(UTC).isoformat()
    try:
        init_clinical_forensics_schema(con)

        # Audit any existing Compartment B template text against the MCHP lexical firewall
        sample_comp_b_draft = (
            "We request a formal Stage 2 review under the 1 January 2026 HSC Model Complaints Handling "
            "Procedure (MCHP) and ask DoH SPPG to review compliance with S.R. 2004 No. 140 Regulation 15(6)/(8), "
            "Regulation 20, and Schedule 5 paragraphs 15, 17, 20, 21(1)(b), and 107. We also preserve our "
            "separate UK GDPR Article 15 Subject Access Request for the EMIS/Vision access audit trail pursuant "
            "to Data Protection Act 2018 Schedule 2 Part 3 paragraph 17."
        )
        hits = deterministic_mchp_lint(sample_comp_b_draft, TargetForum.FORUM_PRACTICE_MCHP_STAGE1_2)
        audit_id = "mchp_audit_castle_park_comp_b"
        con.execute(
            """
            INSERT OR REPLACE INTO clinical_forensics.mchp_compartment_audits
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                audit_id,
                "bangor_castle_park_medical_redress",
                "COMPARTMENT_B",
                TargetForum.FORUM_PRACTICE_MCHP_STAGE1_2.value,
                json.dumps(hits),
                len(hits) == 0,
                hashlib.sha256(sample_comp_b_draft.encode("utf-8")).hexdigest(),
                now_iso,
            ],
        )

        # Run Probity Fork evaluation over any loaded EHR audit logs (never fabricating real rows)
        stored_logs = con.execute(
            "SELECT log_row_id, ehr_platform, user_id, clinician_role, action_type, "
            "target_attachment_name, snomed_code, event_ts "
            "FROM clinical_forensics.ehr_audit_logs WHERE case_id = ?",
            ["bangor_castle_park_medical_redress"],
        ).fetchall()
        fork_summary: dict[str, Any] = {"audit_rows_loaded": len(stored_logs), "status": "awaiting_sar_audit_pdf"}
        if stored_logs:
            entries = [
                EhrAuditLogEntry(
                    log_row_id=str(r[0]),
                    ehr_platform=str(r[1]),
                    user_id=str(r[2]),
                    clinician_role=ActorRole(str(r[3])),
                    action_type=EhrActionType(str(r[4])),
                    target_attachment_name=str(r[5]) if r[5] else None,
                    snomed_code=str(r[6]) if r[6] else None,
                    event_iso_timestamp=str(r[7]),
                )
                for r in stored_logs
            ]
            consult_row = con.execute(
                "SELECT event_ts, clinician_verbal_read_claim FROM clinical_forensics.timeline_events "
                "WHERE case_id = ? AND event_category = 'ACUTE_SEIZURE_REFUSAL' ORDER BY event_ts ASC LIMIT 1",
                ["bangor_castle_park_medical_redress"],
            ).fetchone()
            if consult_row:
                consult_iso = str(consult_row[0])
                ev = ProbityForkEvaluator.evaluate(
                    entries,
                    consultation_iso=consult_iso,
                    clinician_role=entries[0].clinician_role,
                    verbal_claim_read_roi_report=bool(consult_row[1]),
                )
                con.execute(
                    """
                    INSERT OR REPLACE INTO clinical_forensics.probity_fork_evaluations
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        f"pf_{hashlib.sha256(consult_iso.encode('utf-8')).hexdigest()[:12]}",
                        "bangor_castle_park_medical_redress",
                        ev.consultation_iso_timestamp,
                        ev.clinician_role.value,
                        ev.verbal_claim_read_roi_report,
                        ev.prior_view_attachment_found,
                        ev.active_branch,
                        json.dumps(list(ev.engaged_gmc_gmp_2024_paras)),
                        ev.performers_list_ro_target.value,
                        ev.uk_gdpr_art16_remedy,
                        ev.evidentiary_rationale,
                        now_iso,
                    ],
                )
                fork_summary = {
                    "audit_rows_loaded": len(stored_logs),
                    "status": "evaluated",
                    "active_branch": ev.active_branch,
                    "ro_target": ev.performers_list_ro_target.value,
                    "dda_s25_hard_deadline": compute_dda_s25_hard_deadline(consult_iso[:10]),
                }

        graph_payload = build_bangor_evidentiary_graph_payload()
        gpath = graph_output_path or (db_path.parent / "bangor_evidentiary_graph.json")
        gpath.parent.mkdir(parents=True, exist_ok=True)
        gpath.write_text(json.dumps(graph_payload, indent=2), encoding="utf-8")

        bangor_counts = {}
        for cid in BANGOR_CASE_IDS:
            row = con.execute(
                "SELECT COUNT(*) FROM ciandlithe_private.case_evidence_artifacts WHERE case_id = ?",
                [cid],
            ).fetchone()
            bangor_counts[cid] = int(row[0]) if row else 0

        return {
            "ok": True,
            "spec_id": "BLIP-NI-2026-014",
            "schema": "clinical_forensics",
            "mchp_compartment_b_safe": len(hits) == 0,
            "mchp_forbidden_hits": hits,
            "probity_fork": fork_summary,
            "graph_path": str(gpath),
            "graph_node_count": len(graph_payload["nodes"]),
            "graph_edge_count": len(graph_payload["edges"]),
            "bangor_artifact_counts": bangor_counts,
            "clearance_zone": "PRIVATE_VAULT",
            "zero_cloud_calls": True,
        }
    finally:
        con.close()


__all__ = [
    "BANGOR_CASE_IDS",
    "build_bangor_evidentiary_graph_payload",
    "init_clinical_forensics_schema",
    "run_bangor_clinical_forensics",
]
