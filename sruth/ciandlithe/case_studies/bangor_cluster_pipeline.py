# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Bangor 4-Case Cluster & 3-Compartment Representation Pack Builder (`BLIP-NI-2026-014`).

Generates strictly local, zero-egress, lawyer-ready representation dossiers inside
gitignored `stedding/dlithe_vault/representation_packs/`:
  1. `bangor_castle_park_medical_redress/` (5-file dual-track pack + `compartments/`):
     - `compartments/compartment_a_uk_gdpr_sar_ico.md`
     - `compartments/compartment_b_mchp_sppg_nipso_linted.md` (HARD-VERIFIED zero litigation tokens!)
     - `compartments/compartment_c_ecni_dda1995_s25_skeleton.md`
     - `compartments/track5_cta_welfare_and_nihe_unblocking.md`
  2. `bangor_13_belfast_road/` (5-file dual-track pack; Track B criminal food-tampering sealed)
  3. `bangor_56_dufferin_avenue/` (5-file dual-track pack; Track B stalking/hate-crime sealed)
  4. `bangor_shared_tenancy_and_council/` (5-file dual-track pack; LSANI Reg. 34 master roadmap)
  5. `BANGOR-CLUSTER-MASTER-DOSSIER.md` (cross-case clinical-barrier & statutory linkage matrix)

Every generated pack enforces `osint_ceiling_enforced = True`, `analyst_review_required = True`,
and `automated_submission_allowed = False`.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from sruth.ciandlithe.agents.verifiers.mchp_lexical_firewall import (
    VENTO_BANDS_APRIL_2026,
    TargetForum,
    deterministic_mchp_lint,
)

from .bangor_clinical_forensics import BANGOR_CASE_IDS
from .private_case_engine import DEFAULT_PRIVATE_CASES_DB

BANGOR_CASE_META: dict[str, dict[str, str]] = {
    "bangor_castle_park_medical_redress": {
        "track_label": "NI GMS Primary Care, Reflex Epilepsy Refusal, EHR Probity Fork & DDA 1995 Redress",
        "primary_statutes": (
            "S.R. 2004/140 (Regs 15(6)/(8), 18, 20, 26 & Sch. 5 paras 15, 17, 19-21, 32-37, 107); "
            "S.R. 2004/149 & S.R. 2010/222 (SPPG vs NIMDTA RO); DDA 1995 (NI) & S.I. 2006/312 (N.I. 1); "
            "2016 c. 4 (N.I.); UK GDPR & DPA 2018 Sch. 2 Pt. 3 para. 17; S.I. 2012/1916 Reg. 225; "
            "S.R. 1976/175 reg. 2(1)(b); S.R. 2019/77; S.I. 1988/1990 (N.I. 23)"
        ),
        "forum_hint": (
            "Compartment A: ICO s.165 · Compartment B: MCHP Stage 1/2 -> SPPG Para. 107 / RO -> NIPSO · "
            "Compartment C: ECNI s.28 -> NI County Court DDA s.25 (6m-1d cliff) · Track 5: DfC NI & NIHE"
        ),
    },
    "bangor_13_belfast_road": {
        "track_label": "13 Belfast Road, Bangor — Disability/Speech Harassment & Track B Food-Tampering Hold",
        "primary_statutes": (
            "Protection from Harassment (NI) Order 1997 (Arts. 3-6); DDA 1995 (NI — auxiliary aid speech); "
            "Human Rights Act 1998 (Arts. 8 & 10); Offences Against the Person Act 1861 (ss.24, 42, 47 — Track B sealed)"
        ),
        "forum_hint": "Track A: NI County Court / Housing Rights / Ards & North Down BC · Track B: PSNI / PPS NI (sealed)",
    },
    "bangor_56_dufferin_avenue": {
        "track_label": "56 Dufferin Avenue, Bangor — Stalking, Acoustic Law, Hostility & Reflex Epilepsy Regression",
        "primary_statutes": (
            "Protection from Stalking Act (NI) 2022; Protection from Harassment (NI) Order 1997; "
            "Noise Act 1996 (34 dBA night rule); Clean Neighbourhoods and Environment Act (NI) 2011; "
            "Private Tenancies (NI) Order 2006 / Act (NI) 2022; Rent (NI) Order 1978 Art. 54"
        ),
        "forum_hint": "Track A: Ards & North Down BC / NI County Court / KBD · Track B: PSNI / PPS NI (sealed)",
    },
    "bangor_shared_tenancy_and_council": {
        "track_label": "Bangor Shared Tenancy Master Framework — Acoustic Law, DARVO & LSANI Pillar I-III",
        "primary_statutes": (
            "Southwark LBC v Mills [1999]; Protection from Harassment (NI) Order 1997; "
            "Defamation Act (NI) 2022; Criminal Law Act (NI) 1967 s.5(3) (Track B sealed); "
            "JSB NI Green Book (6th Ed.); LSANI Legal Aid Reg. 34"
        ),
        "forum_hint": "Pillar I: County Court / High Court KBD · Pillar II: PSNI/PPS NI · Pillar III: LSANI / Housing Rights",
    },
}


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def _render_compartments(castle_dir: Path, generated_at: str) -> dict[str, Any]:
    """Write Compartments A/B/C and Track 5 scaffolds with hard MCHP lexical lint on Compartment B."""
    comp_dir = castle_dir / "compartments"
    comp_dir.mkdir(parents=True, exist_ok=True)

    comp_a = (
        "# Compartment A — UK GDPR Art. 15 SAR & Unredacted EHR Access Audit Trail Demand\n\n"
        f"> Generated: `{generated_at}` | `analyst_review_required = True` | `automated_submission_allowed = False`\n\n"
        "**Addressee**: Practice Data Controller / Data Protection Officer — Castle Park Medical, Bangor  \n"
        "**Regulatory Escalation (if > 1 calendar month)**: Information Commissioner's Office (ICO) under **Data Protection Act 2018 s. 165**.\n\n"
        "## Statutory Requests\n"
        "1. Full copy of the patient health record (UK GDPR **Art. 15(1)** & **Art. 12(3)** one-calendar-month statutory window).\n"
        "2. Complete user-stamped **EMIS Web / Vision** access audit trail rows covering `VIEW_ATTACHMENT`, `VIEW_RECORD`, `WRITE_NOTE`, `CODE_ENTRY`, and `MODIFY_PRIOR_ENTRY` for the uploaded Republic of Ireland specialist neurology report.\n"
        "3. **Clinician identity non-redaction notice**: Pursuant to **DPA 2018 Schedule 2, Part 3, Paragraph 17(1)(a) & (2)** (*assumption of reasonableness for health workers*), disclosing the identity of health professionals (s. 204) contained in a health record (s. 205) is presumed reasonable absent a certified **Schedule 3 Part 2** serious-harm restriction.\n"
        "4. Reserve **UK GDPR Art. 16** (factual rectification addendum or supplementary notice of dispute) and **Art. 19** downstream notification upon audit-log receipt.\n"
        "5. **Compartmentalisation note**: Keep this pure data-protection notice separate from MCHP Stage 1/2 correspondence.\n"
    )

    comp_b = (
        "# Compartment B — HSC MCHP Stage 1/2, DoH SPPG Contract Oversight & NIPSO Clinical Review\n\n"
        f"> Generated: `{generated_at}` | `mchp_lexical_guard = ON` | `analyst_review_required = True` | `automated_submission_allowed = False`\n\n"
        "**Addressee**: Practice Complaints Manager (Castle Park Medical, Bangor) · **DoH SPPG** (`complaints.sppg@hscni.net`, 12–22 Linenhall Street, Belfast BT2 8BS) · Patient and Client Council (`0800 917 0222`).\n\n"
        "## 1. GMS Contractual & Clinical-Safety Issues (*S.R. 2004 No. 140*)\n"
        "- **Registration & Alternative Documentation**: Confirm standalone BSO NHAIS registration status (**Form HS200/2021** or **Form HSC/R1 V3/2021** p. 8 alternative-document accommodation via `0300 555 0113`) and **Schedule 5 paragraphs 15, 17, and 32–37**.\n"
        "- **Immediately Necessary & Emergency Core-Hours Care**: Review handling during witnessed acute neurological symptoms against **Regulation 15(3), (6), and (8)** and **Regulation 20** (*core-hours emergency arrangements*).\n"
        "- **List Removal & Subsequent Appointment Offer**: Address whether any removal complied with **Schedule 5 paragraph 20** (warning and removal register) or **paragraph 21(1)(b)** (which requires a prior police report), noting any routine appointment offer issued four days later.\n\n"
        "## 2. Requested Administrative & Contractual Action\n"
        "- DoH SPPG review of whether a **Schedule 5 paragraph 107** Remedial or Breach Notice is warranted (distinct from SPPG Honest Broker conciliation, which requires all-party consent).\n"
        "- Confirmation of clinician grade under **S.R. 2004 No. 149** and **S.R. 2010 No. 222** so any Responsible Officer review routes appropriately to **DoH SPPG RO** or **NIMDTA RO** (if GP Registrar).\n"
        "- Final written Stage 2 outcome notice confirming exhaustion of the **1 January 2026 HSC MCHP** for referral to **NIPSO** under **Public Services Ombudsman Act (Northern Ireland) 2016** ss. 15(2)(b) and 16(2)(b).\n"
    )

    mchp_hits = deterministic_mchp_lint(comp_b, TargetForum.FORUM_PRACTICE_MCHP_STAGE1_2)
    assert not mchp_hits, f"Compartment B MCHP lexical firewall violation: {mchp_hits}"

    comp_c = (
        "# Compartment C — OFFLINE ECNI s. 28 Conciliation & DDA 1995 s. 25 NI County Court Skeleton\n\n"
        f"> Generated: `{generated_at}` | **KEEP OFFLINE UNTIL MCHP STAGE 2 COMPLETES OR 6m-1d CLIFF APPROACHES** | `analyst_review_required = True`\n\n"
        "> [!CAUTION]\n"
        "> **NEVER cite the GB *Equality Act 2010* on Northern Ireland claims.** Governing law is the **Disability Discrimination Act 1995 (NI extent)** as amended by **S.I. 2006/312 (N.I. 1)**.\n\n"
        "## Key Statutory Provisions & Liability Anchors\n"
        "- **DDA 1995 ss. 19–21**: Refusal/omission of primary-care services and failure to make reasonable adjustments.\n"
        "- **DDA 1995 s. 58(1)–(3)**: Partnership liability for reception staff in course of employment and sessional locum / registrar acts as agent.\n"
        "- **DDA 1995 s. 57 & s. 55**: Individual liability for knowingly aiding unlawful acts and victimisation.\n"
        "- **ECNI s. 28 & s. 56**: Confidential conciliation and statutory information questionnaire.\n"
        "- **Hard Limitation Rule**: `(act_date + 6 months) - 1 day` per **Schedule 3 Part II Paragraph 6(1)**.\n\n"
        "## Persuasive 6 April 2026 Ninth Addendum *Vento* Bands (GBP, Reference Only)\n"
        f"- Lower: `£{VENTO_BANDS_APRIL_2026['LOWER_1300_12600']['low']:,.0f} – £{VENTO_BANDS_APRIL_2026['LOWER_1300_12600']['high']:,.0f}`\n"
        f"- Middle: `£{VENTO_BANDS_APRIL_2026['MIDDLE_12600_37700']['low']:,.0f} – £{VENTO_BANDS_APRIL_2026['MIDDLE_12600_37700']['high']:,.0f}`\n"
        f"- Upper: `£{VENTO_BANDS_APRIL_2026['UPPER_37700_62900']['low']:,.0f} – £{VENTO_BANDS_APRIL_2026['UPPER_37700_62900']['high']:,.0f}`\n"
        "- Exceptional: `> £62,900`\n"
    )

    track_5 = (
        "# Track 5 — Cross-Border CTA Welfare (UC50 / LCWRA, PIP) & NIHE Homelessness Unblocking\n\n"
        f"> Generated: `{generated_at}` | `analyst_review_required = True` | `automated_submission_allowed = False`\n\n"
        "## 1. DfC NI Universal Credit (UC50 / LCWRA) Without Obstructed NI GP Fit Note\n"
        "- Cite **S.R. 1976 No. 175 reg. 2(1)(b)** (as substituted by **S.R. 2010 No. 55**): alternative medical evidence sufficient in the circumstances (SEHSCT OOH/A&E discharge records + RoI specialist/DSP-accepted reports + GP registration obstruction proof).\n"
        "- Cite **S.R. 2019 No. 77** (1 Feb 2019 UK–Ireland CTA Social Security Convention) and **S.R. 2016 No. 216 regs. 28, 40–41**.\n"
        "- Backdating / revision / supersession: **S.R. 2016 No. 221 regs. 9, 24, 26 & Sch. 1 Pt. 3**.\n\n"
        "## 2. DfC NI PIP Initiation\n"
        "- **S.R. 2016 No. 217 regs. 8–10, 16**: No GP fit note required to initiate; submit hospital/RoI specialist evidence directly.\n\n"
        "## 3. NIHE Part II Homelessness Reasonable-Adjustment Notice\n"
        "- **Housing (NI) Order 1988 Part II (arts. 5, 6B, 7–11)** + **DDA 1995 ss. 19–21, 21B, 21D, 21E**.\n"
        "- **s. 21D(2)(b)** places the legal justification onus on NIHE against single-day unassisted packing or simultaneous in-person attendance demands during crisis transfers.\n\n"
        "## 4. Emergency Pharmacy Supply Fallback\n"
        "- **Human Medicines Regulations 2012 (S.I. 2012/1916 Reg. 225(3)/(4)(b) & Sch. 23 para. 4)** — smallest asthma aerosol pack; up to 30 days standard non-controlled POM.\n"
    )

    (comp_dir / "compartment_a_uk_gdpr_sar_ico.md").write_text(comp_a, encoding="utf-8")
    (comp_dir / "compartment_b_mchp_sppg_nipso_linted.md").write_text(comp_b, encoding="utf-8")
    (comp_dir / "compartment_c_ecni_dda1995_s25_skeleton.md").write_text(comp_c, encoding="utf-8")
    (comp_dir / "track5_cta_welfare_and_nihe_unblocking.md").write_text(track_5, encoding="utf-8")
    return {
        "compartments_dir": str(comp_dir),
        "compartment_b_mchp_lint_hits": mchp_hits,
        "compartment_b_safe_to_dispatch": len(mchp_hits) == 0,
    }


def build_bangor_cluster_representation_packs(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    *,
    output_root: Path | None = None,
) -> dict[str, Any]:
    """Generate 4 Bangor 5-file representation packs + Compartments A/B/C/Track 5 + Master Dossier."""
    out_dir = output_root or (db_path.parent / "representation_packs")
    out_dir.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(UTC).isoformat()

    con = duckdb.connect(str(db_path), read_only=True)
    packs_written: list[dict[str, Any]] = []
    matrix_rows: list[dict[str, Any]] = []

    try:
        has_arts = _table_exists(con, "ciandlithe_private", "case_evidence_artifacts")
        has_turns = _table_exists(con, "ciandlithe_private", "case_email_chronology")
        has_queries = _table_exists(con, "ciandlithe_private", "case_email_search_queries")
        has_stats = _table_exists(con, "ciandlithe_private", "case_statistical_estimates")
        has_gdocs = _table_exists(con, "ciandlithe_private", "case_gdocs_documents")
        has_ents = _table_exists(con, "ciandlithe_private", "case_search_entities")

        for cid in BANGOR_CASE_IDS:
            meta = BANGOR_CASE_META[cid]
            cat = con.execute(
                "SELECT title, jurisdiction, institution, summary, artifact_count, email_turn_count "
                "FROM ciandlithe_private.case_studies_catalog WHERE case_id = ?",
                [cid],
            ).fetchone()
            title = str(cat[0]) if cat else cid
            jurisdiction = str(cat[1]) if cat else "UK-NIR"
            institution = str(cat[2]) if cat else "Bangor Case Vault"
            summary = str(cat[3]) if cat else meta["track_label"]

            artifacts = (
                con.execute(
                    "SELECT artifact_id, file_name, modality, sha256, file_ext "
                    "FROM ciandlithe_private.case_evidence_artifacts WHERE case_id = ? ORDER BY file_name LIMIT 500",
                    [cid],
                ).fetchall()
                if has_arts
                else []
            )
            turns = (
                con.execute(
                    "SELECT COALESCE(sent_at_iso, 'UNDATED'), source_file_name, sender, raw_subject "
                    "FROM ciandlithe_private.case_email_chronology WHERE case_id = ? "
                    "ORDER BY COALESCE(sent_at_iso, '9999-12-31') LIMIT 200",
                    [cid],
                ).fetchall()
                if has_turns
                else []
            )
            queries = (
                con.execute(
                    "SELECT dialect, query_text FROM ciandlithe_private.case_email_search_queries WHERE case_id = ? ORDER BY dialect",
                    [cid],
                ).fetchall()
                if has_queries
                else []
            )
            gdocs = (
                con.execute(
                    "SELECT file_name, source_origin, section_count FROM ciandlithe_private.case_gdocs_documents "
                    "WHERE matched_case_ids_json LIKE ?",
                    [f'%"{cid}"%'],
                ).fetchall()
                if has_gdocs
                else []
            )
            crim_entities = (
                con.execute(
                    "SELECT entity_kind, entity_value FROM ciandlithe_private.case_search_entities "
                    "WHERE case_id = ? AND (track_isolation = 'CRIMINAL_HOLD' OR safety_hold = TRUE)",
                    [cid],
                ).fetchall()
                if has_ents
                else []
            )
            stat = (
                con.execute(
                    "SELECT currency, track_id, corroboration_index, timeline_p10_months, timeline_p50_months, "
                    "timeline_p90_months, quantum_p10, quantum_p50, quantum_p90 "
                    "FROM ciandlithe_private.case_statistical_estimates WHERE case_id = ?",
                    [cid],
                ).fetchone()
                if has_stats
                else None
            )

            case_dir = out_dir / cid
            case_dir.mkdir(parents=True, exist_ok=True)

            exec_brief = (
                f"# {title}\n\n"
                f"- **Case ID**: `{cid}`\n"
                f"- **Umbrella**: `bangor_ni_umbrella`\n"
                f"- **Jurisdiction**: `{jurisdiction}`\n"
                f"- **Track**: {meta['track_label']}\n"
                f"- **Institutions**: {institution}\n"
                f"- **Primary Statutes**: {meta['primary_statutes']}\n"
                f"- **Forum Strategy**: {meta['forum_hint']}\n"
                f"- **Governance**: `osint_ceiling_enforced = True`, `analyst_review_required = True`, `automated_submission_allowed = False`\n\n"
                f"## Summary\n{summary}\n\n"
                f"## Evidence Footprint\n"
                f"- Indexed Vault Artifacts: `{len(artifacts)}`\n"
                f"- Email/SMS Turns: `{len(turns)}`\n"
                f"- Linked Google Docs / Deep Research: `{len(gdocs)}`\n"
                f"- Sealed Track B `CRIMINAL_HOLD` Entities: `{len(crim_entities)}`\n"
            )
            (case_dir / "01_executive_case_brief.md").write_text(exec_brief, encoding="utf-8")

            chron_lines = [f"# Chronology & Cross-References — {title}\n"]
            for dt_s, fname, sender, subj in turns[:80]:
                chron_lines.append(f"- `{dt_s}` | `{fname}` | {sender} | {subj}")
            if not turns:
                chron_lines.append("- No timestamped email/SMS turns loaded yet for this case.")
            (case_dir / "02_chronology_and_contradictions.md").write_text("\n".join(chron_lines) + "\n", encoding="utf-8")

            elem_lines = [
                f"# Elements of Claim, Statutes & Cross-Case Links — {title}\n",
                f"- **Statutes**: {meta['primary_statutes']}",
                "- **Bangor Clinical Cross-Link**: Castle Park Medical clinical barriers (`COGNITIVE_REFLEX_EPILEPSY`, `CPTSD`, `CERVICAL_SKULL_INJURY`, `TMJ_NERVE`, `UNILATERAL_HEARING_LOSS_VOLUME`) corroborate *talem qualem* causation and auxiliary-aid bedroom speech protections across 13 Belfast Road and 56 Dufferin Avenue.",
                f"- **Statistical Estimate**: `{stat[1] if stat else 'pending'}` | Corroboration: `{stat[2] if stat else 'n/a'}`",
            ]
            (case_dir / "03_elements_of_claim_and_gaps.md").write_text("\n".join(elem_lines) + "\n", encoding="utf-8")

            bundle_idx = {
                "case_id": cid,
                "umbrella_group": "bangor_ni_umbrella",
                "generated_at_utc": now_iso,
                "osint_ceiling_enforced": True,
                "analyst_review_required": True,
                "automated_submission_allowed": False,
                "track_a_civil_artifacts": [
                    {"artifact_id": r[0], "file_name": r[1], "modality": r[2], "sha256": r[3], "ext": r[4]}
                    for r in artifacts
                ],
                "track_b_criminal_hold_isolated": [
                    {"entity_kind": r[0], "entity_value": r[1], "sealed": True} for r in crim_entities
                ],
                "linked_gdocs": [{"file_name": g[0], "origin": g[1], "sections": g[2]} for g in gdocs],
            }
            (case_dir / "04_dual_track_bundle_index.json").write_text(json.dumps(bundle_idx, indent=2), encoding="utf-8")

            q_lines = [f"# Email / IG / SMS Search Queries & Next Actions — {title}\n"]
            for dialect, qtext in queries:
                q_lines.append(f"### `{dialect}`\n```text\n{qtext}\n```\n")
            if not queries:
                q_lines.append("- Run `vault_cli --stage extract-lexicon` to compile ready-to-paste queries.")
            (case_dir / "05_search_queries_and_next_actions.md").write_text("\n".join(q_lines) + "\n", encoding="utf-8")

            extra: dict[str, Any] = {}
            if cid == "bangor_castle_park_medical_redress":
                extra = _render_compartments(case_dir, now_iso)

            packs_written.append(
                {
                    "case_id": cid,
                    "path": str(case_dir),
                    "artifacts": len(artifacts),
                    "email_turns": len(turns),
                    "gdocs_linked": len(gdocs),
                    "criminal_hold_entities": len(crim_entities),
                    **extra,
                }
            )
            matrix_rows.append(
                {
                    "case_id": cid,
                    "artifacts": len(artifacts),
                    "turns": len(turns),
                    "gdocs": len(gdocs),
                    "crim_hold": len(crim_entities),
                    "track": str(stat[1]) if stat else "pending",
                    "currency": str(stat[0]) if stat else "GBP",
                }
            )

        master_lines = [
            "# Bangor NI Case Cluster Master Dossier (`bangor_ni_umbrella` × `BLIP-NI-2026-014`)\n",
            f"> Generated: `{now_iso}` | **Zone-B `PRIVATE_VAULT` (gitignored)** | `analyst_review_required = True` | `automated_submission_allowed = False`\n",
            "| Case ID | Artifacts | Email/SMS Turns | Linked GDocs | Track B Sealed | Statutory Track | Currency |",
            "| --- | ---: | ---: | ---: | ---: | --- | --- |",
        ]
        for r in matrix_rows:
            master_lines.append(
                f"| `{r['case_id']}` | {r['artifacts']} | {r['turns']} | {r['gdocs']} | {r['crim_hold']} | `{r['track']}` | `{r['currency']}` |"
            )
        master_lines.extend(
            [
                "",
                "## Cross-Case Evidentiary Spine",
                "1. **Castle Park Medical (`bangor_castle_park_medical_redress`)** anchors the primary-care GMS Breach, EHR Audit-Log Probity Fork (SPPG vs NIMDTA RO), 3-compartment MCHP firewall (`1 Jan 2026`), and DDA 1995 s. 25 `6m-1d` watchdog.",
                "2. **13 Belfast Road (`bangor_13_belfast_road`)** preserves the rescued extensionless incident note (disability/speech-accessibility targeting + sealed Track B food-tampering hold).",
                "3. **56 Dufferin Avenue (`bangor_56_dufferin_avenue`)** links stalking architecture, NI noise/acoustic thresholds, hate-crime research, and trauma/reflex-epilepsy regression.",
                "4. **Bangor Master Track (`bangor_shared_tenancy_and_council`)** synthesises *Southwark LBC v Mills*, 34 dBA night limits, *talem qualem* causation, JSB NI Green Book (6th Ed.), and LSANI Reg. 34 legal aid.",
            ]
        )
        master_path = out_dir / "BANGOR-CLUSTER-MASTER-DOSSIER.md"
        master_path.write_text("\n".join(master_lines) + "\n", encoding="utf-8")

        return {
            "ok": True,
            "spec_id": "BLIP-NI-2026-014",
            "umbrella_group": "bangor_ni_umbrella",
            "packs_written": packs_written,
            "master_dossier_path": str(master_path),
            "clearance_zone": "PRIVATE_VAULT",
            "zero_cloud_calls": True,
        }
    finally:
        con.close()


__all__ = [
    "BANGOR_CASE_META",
    "build_bangor_cluster_representation_packs",
]
