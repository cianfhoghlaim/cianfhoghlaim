"""Priority-6 Dual-Track Legal Representation Pack Builder (`sruth/ciandlithe`).

Builds structured, lawyer-ready, zero-egress dossiers strictly inside gitignored
`stedding/dlithe_vault/representation_packs/<case_id>/` for the 6 priority tracks:
  1. `qub_equality_act_nipso`
  2. `uog_dean_of_students_and_mgo`
  3. `belfast_bangor_repo_tracked`
  4. `belfast_earlscourt_deposit_lockout_psni`
  5. `willow_park_case`
  6. `eric_employer_breach`

Each pack writes 5 structured files + master `PRIORITY-6-CASE-PLANNING-MATRIX.md`:
  - `01_executive_case_brief.md`
  - `02_chronology_and_contradictions.md`
  - `03_elements_of_claim_and_gaps.md`
  - `04_dual_track_bundle_index.json` (hard-isolates Track A Civil vs Track B CRIMINAL_HOLD!)
  - `05_search_queries_and_next_actions.md`
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from .private_case_engine import DEFAULT_DLITHE_VAULT_ROOT, DEFAULT_PRIVATE_CASES_DB

PRIORITY_6_CASE_IDS: tuple[str, ...] = (
    "qub_equality_act_nipso",
    "uog_dean_of_students_and_mgo",
    "bangor_castle_park_medical_redress",
    "bangor_13_belfast_road",
    "bangor_56_dufferin_avenue",
    "bangor_shared_tenancy_and_council",
    "belfast_earlscourt_deposit_lockout_psni",
    "willow_park_case",
    "eric_employer_breach",
)

CASE_REPRESENTATION_META: dict[str, dict[str, str]] = {
    "qub_equality_act_nipso": {
        "track_label": "NI Equality / Higher Education / NIPSO",
        "primary_statutes": "DDA 1995 (NI as amended), SENDO 2005, Public Interest Disclosure (NI) Order 1998, Public Services Ombudsman Act (NI) 2016",
        "forum_hint": "NI County Court / OITFET / NIPSO (NOTE: NIPSO does NOT stay private landlord limitation clocks)",
    },
    "uog_dean_of_students_and_mgo": {
        "track_label": "ROI Tertiary Education / Reasonable Accommodation / Ombudsman",
        "primary_statutes": "Equal Status Acts 2000-2018, Disability Act 2005, Universities Act 1997, QA611, GDPR/DPA 2018, Ombudsman Act 1980-2012",
        "forum_hint": "WRC (Equal Status) / Office of the Ombudsman (Ireland) / High Court JR review",
    },
    "bangor_castle_park_medical_redress": {
        "track_label": "NI GMS Primary Care, Reflex Epilepsy Refusal & DDA 1995 Redress (Castle Park Medical, Bangor)",
        "primary_statutes": "S.R. 2004/140 (Regs 15, 18, 20, 26 & Sch. 5), S.R. 2004/149, S.R. 2010/222, DDA 1995 (NI), 2016 c. 4 (N.I.), DPA 2018 Sch. 2 para. 17",
        "forum_hint": "Compartment A: ICO · Compartment B: MCHP/SPPG/NIPSO · Compartment C: ECNI/County Court DDA s.25 (6m-1d cliff)",
    },
    "bangor_13_belfast_road": {
        "track_label": "13 Belfast Road, Bangor — Disability/Speech Harassment & Food-Tampering Hold",
        "primary_statutes": "Protection from Harassment (NI) Order 1997, DDA 1995 (NI), Human Rights Act 1998, OAPA 1861 (Track B sealed)",
        "forum_hint": "Track A: NI County Court / Ards & North Down BC · Track B: PSNI / PPS NI (sealed)",
    },
    "bangor_56_dufferin_avenue": {
        "track_label": "56 Dufferin Avenue, Bangor — Stalking, Acoustic Law & Reflex Epilepsy Regression",
        "primary_statutes": "Protection from Stalking Act (NI) 2022, Noise Act 1996, Private Tenancies (NI) Order 2006 / Act (NI) 2022",
        "forum_hint": "Track A: Ards & North Down BC / NI County Court / KBD · Track B: PSNI / PPS NI (sealed)",
    },
    "bangor_shared_tenancy_and_council": {
        "track_label": "Bangor Shared Tenancy Master Framework & LSANI Pillar I-III",
        "primary_statutes": "Private Tenancies (NI) Order 2006 / Act (NI) 2022, Protection from Harassment (NI) Order 1997, Defamation Act (NI) 2022",
        "forum_hint": "Ards & North Down Borough Council / NI County Court / KBD / LSANI",
    },
    "belfast_earlscourt_deposit_lockout_psni": {
        "track_label": "NI Deposit Escrow, Unlawful Eviction & PSNI Threat-to-Life",
        "primary_statutes": "Tenancy Deposit Schemes Regs (NI) 2012, Rent (NI) Order 1978 Art. 54, Housing (NI) Order 1988, Limitation (NI) Order 1989 Art. 7 & Arts. 48-50",
        "forum_hint": "Track A: NI County Court / Belfast City Council / NIHE · Track B: PSNI / PPS NI (sealed)",
    },
    "willow_park_case": {
        "track_label": "ROI Domestic / Family Abuse Safety-Hold & Tenancy Review",
        "primary_statutes": "Domestic Violence Act 2018 (Safety/Protection/Barring Orders & s.39 coercive control), Non-Fatal Offences Against the Person Act 1997, Residential Tenancies Acts 2004-2024",
        "forum_hint": "Track A: District Court Family Law / RTB · Track B: An Garda Síochána (sealed safety-hold)",
    },
    "eric_employer_breach": {
        "track_label": "Cross-Border NI/ROI Crypto Threat-to-Life & Employment/Harassment",
        "primary_statutes": "Track B: Offences Against the Person / Non-Fatal Offences Against the Person Act 1997 / Fraud & Cybercrime · Track A: DDA 1995 (NI ss.57-58), Protection from Harassment (NI) Order 1997",
        "forum_hint": "Track B (Primary Preservation): PSNI/PPS NI & Garda/GNECB (sealed) · Track A: OITFET / High Court KBD",
    },
}


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def build_priority6_representation_packs(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    *,
    output_root: Path | None = None,
) -> dict[str, Any]:
    """Generate dual-track solicitor-ready packs for the 6 priority cases inside `stedding/`."""
    out_dir = output_root or (db_path.parent / "representation_packs")
    out_dir.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(UTC).isoformat()

    con = duckdb.connect(str(db_path), read_only=True)
    matrix_rows: list[dict[str, Any]] = []
    packs_written: list[dict[str, Any]] = []

    try:
        has_arts = _table_exists(con, "ciandlithe_private", "case_evidence_artifacts")
        has_turns = _table_exists(con, "ciandlithe_private", "case_email_chronology")
        has_queries = _table_exists(con, "ciandlithe_private", "case_email_search_queries")
        has_stats = _table_exists(con, "ciandlithe_private", "case_statistical_estimates")
        has_ents = _table_exists(con, "ciandlithe_private", "case_search_entities")
        has_gdocs = _table_exists(con, "ciandlithe_private", "case_gdocs_documents")
        has_iocs = _table_exists(con, "ciandlithe_private", "case_crypto_threat_iocs")

        for cid in PRIORITY_6_CASE_IDS:
            meta = CASE_REPRESENTATION_META[cid]
            cat = con.execute(
                "SELECT title, jurisdiction, institution, summary, artifact_count, email_turn_count "
                "FROM ciandlithe_private.case_studies_catalog WHERE case_id = ?",
                [cid],
            ).fetchone()
            title = str(cat[0]) if cat else cid
            jurisdiction = str(cat[1]) if cat else "IE / UK-NIR"
            institution = str(cat[2]) if cat else "Private Case Vault"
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
            crim_entities = (
                con.execute(
                    "SELECT entity_kind, entity_value FROM ciandlithe_private.case_search_entities "
                    "WHERE case_id = ? AND (track_isolation = 'CRIMINAL_HOLD' OR safety_hold = TRUE)",
                    [cid],
                ).fetchall()
                if has_ents
                else []
            )
            iocs = (
                con.execute(
                    "SELECT ioc_kind, ioc_value, source_table, source_record_id "
                    "FROM ciandlithe_private.case_crypto_threat_iocs WHERE case_id = ?",
                    [cid],
                ).fetchall()
                if has_iocs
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
            stat = (
                con.execute(
                    "SELECT currency, track_id, corroboration_index, timeline_p10_months, timeline_p50_months, "
                    "timeline_p90_months, quantum_p10, quantum_p50, quantum_p90, nipso_non_stay_warning "
                    "FROM ciandlithe_private.case_statistical_estimates WHERE case_id = ?",
                    [cid],
                ).fetchone()
                if has_stats
                else None
            )

            case_dir = out_dir / cid
            case_dir.mkdir(parents=True, exist_ok=True)

            # 01 Executive Case Brief
            brief_lines = [
                f"# {title}",
                "",
                f"- **Case ID**: `{cid}`",
                f"- **Jurisdiction**: `{jurisdiction}`",
                f"- **Track Label**: {meta['track_label']}",
                f"- **Institution(s) / Forum**: {institution} · {meta['forum_hint']}",
                f"- **Primary Statutes**: {meta['primary_statutes']}",
                "- **Clearance**: `PRIVATE_VAULT` (Zero-Egress · `analyst_review_required = True` · `automated_submission_allowed = False`)",
                f"- **Generated**: {now_iso}",
                "",
                "## Summary",
                summary,
                "",
                "## Current Evidence Footprint",
                f"- Live artifacts indexed: **{len(artifacts)}**",
                f"- Email chronology turns: **{len(turns)}**",
                f"- Linked Google Docs / Takeout legal docs: **{len(gdocs)}**",
                f"- Quarantined `CRIMINAL_HOLD` entities: **{len(crim_entities)}**",
                f"- Offline crypto/threat IOCs (`CRIMINAL_HOLD`): **{len(iocs)}**",
            ]
            if stat:
                brief_lines += [
                    "",
                    "## Indicative Planning Metrics (`reference_only = True`)",
                    f"- Track: `{stat[1]}` · Currency: `{stat[0]}` · Corroboration index: **{float(stat[2]):.2f}**",
                    f"- Timeline (P10/P50/P90): **{stat[3]} / {stat[4]} / {stat[5]} months**",
                    f"- Indicative Quantum (P10/P50/P90): **{stat[0]} {float(stat[6]):,.0f} / {float(stat[7]):,.0f} / {float(stat[8]):,.0f}**",
                    f"- NIPSO Non-Stay Warning: **{bool(stat[9])}**",
                ]
            (case_dir / "01_executive_case_brief.md").write_text("\n".join(brief_lines) + "\n", encoding="utf-8")

            # 02 Chronology & Contradictions
            chron_lines = [
                f"# Chronology — {cid}",
                "",
                "| Date (ISO) | Source | Sender | Subject |",
                "| :--- | :--- | :--- | :--- |",
            ]
            for dt, src, sender, subj in turns:
                chron_lines.append(
                    f"| `{str(dt)[:10]}` | `{str(src)[:40]}` | {str(sender).replace('|', '/')[:35]} | {str(subj).replace('|', '/')[:60]} |"
                )
            (case_dir / "02_chronology_and_contradictions.md").write_text("\n".join(chron_lines) + "\n", encoding="utf-8")

            # 03 Elements of Claim & Gaps
            gaps = []
            if len(turns) == 0:
                gaps.append("Export Hotmail / Gmail / iCloud / M365 archives into `stedding/dlithe_vault/email_exports/` and run `email-sync` + `discover-emails`.")
            if len(artifacts) == 0:
                gaps.append("Drop core screenshots/PDFs (e.g., TDS NI `NI31001306`, hospital dates, PSNI refs) into the case evidence folder and run `intake`.")
            if cid in {"willow_park_case", "eric_employer_breach"}:
                gaps.append("Complete Instagram account export requests (`ig-export-plan`) and ingest DMs (`ig-sync`) to capture timestamped messages under `CRIMINAL_HOLD`.")
            gaps.append("Have a qualified NI/ROI solicitor verify limitation dates, Art. 7 Date of Knowledge, and track separation prior to any filing or police referral.")
            gap_lines = [
                f"# Elements, Merged Google Docs & Missing-Evidence Checklist — {cid}",
                "",
                "## Merged Google Docs / Takeout Legal Processing Docs",
                *([f"- `{fn}` (`{orig}`, {sc} sections)" for fn, orig, sc in gdocs] or ["- _None matched yet._"]),
                "",
                "## Prioritised Gaps & Next Actions",
                *[f"- [ ] {g}" for g in gaps],
            ]
            (case_dir / "03_elements_of_claim_and_gaps.md").write_text("\n".join(gap_lines) + "\n", encoding="utf-8")

            # 04 Dual-Track Bundle Index (hard segregation!)
            bundle_index = {
                "case_id": cid,
                "jurisdiction": jurisdiction,
                "generated_at_utc": now_iso,
                "reference_only": True,
                "analyst_review_required": True,
                "automated_submission_allowed": False,
                "track_a_civil": {
                    "artifact_count": len(artifacts),
                    "artifacts": [
                        {"artifact_id": str(a[0]), "file_name": str(a[1]), "modality": str(a[2]), "sha256": str(a[3])}
                        for a in artifacts
                    ],
                },
                "track_b_criminal_hold": {
                    "strictly_segregated_from_civil_order24": True,
                    "quarantined_entity_count": len(crim_entities),
                    "crypto_threat_ioc_count": len(iocs),
                    "crypto_threat_iocs": [
                        {"ioc_kind": str(k), "ioc_value": str(v), "source_table": str(st), "source_record_id": str(sr)}
                        for k, v, st, sr in iocs
                    ],
                },
            }
            (case_dir / "04_dual_track_bundle_index.json").write_text(json.dumps(bundle_index, indent=2), encoding="utf-8")

            # 05 Search Queries & Next Actions
            q_lines = [
                f"# Copy-Ready Search Queries & Next Actions — {cid}",
                "",
                *[f"## `{dialect}`\n```text\n{qtext}\n```\n" for dialect, qtext in queries],
            ]
            if not queries:
                q_lines.append("_Run `vault_cli --stage extract-lexicon` to populate compiled queries._")
            (case_dir / "05_search_queries_and_next_actions.md").write_text("\n".join(q_lines) + "\n", encoding="utf-8")

            row = {
                "case_id": cid,
                "jurisdiction": jurisdiction,
                "artifacts": len(artifacts),
                "email_turns": len(turns),
                "gdocs": len(gdocs),
                "criminal_hold_entities": len(crim_entities),
                "crypto_iocs": len(iocs),
                "nipso_non_stay": bool(stat[9]) if stat else False,
                "pack_dir": str(case_dir),
            }
            matrix_rows.append(row)
            packs_written.append(row)

        # Write Master Matrix
        mat_lines = [
            "# Priority-6 Case Planning & Representation Matrix (PRIVATE_VAULT)",
            "",
            f"Generated: `{now_iso}` · Zero-Egress Local Vault · `automated_submission_allowed = False`",
            "",
            "| Case ID | Jur. | Artifacts | Email Turns | Merged GDocs | CRIMINAL_HOLD Ents | Crypto IOCs | NIPSO Non-Stay |",
            "| :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: |",
            *[
                f"| `{r['case_id']}` | `{r['jurisdiction']}` | {r['artifacts']} | {r['email_turns']} | {r['gdocs']} | {r['criminal_hold_entities']} | {r['crypto_iocs']} | {'YES' if r['nipso_non_stay'] else '—'} |"
                for r in matrix_rows
            ],
        ]
        matrix_path = out_dir / "PRIORITY-6-CASE-PLANNING-MATRIX.md"
        matrix_path.write_text("\n".join(mat_lines) + "\n", encoding="utf-8")

        return {
            "ok": True,
            "packs_generated": len(packs_written),
            "output_root": str(out_dir),
            "matrix_path": str(matrix_path),
            "cases": packs_written,
            "clearance_zone": "PRIVATE_VAULT",
            "automated_submission_allowed": False,
        }
    finally:
        con.close()


__all__ = [
    "CASE_REPRESENTATION_META",
    "PRIORITY_6_CASE_IDS",
    "build_priority6_representation_packs",
]
