# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Five-Domain Master Dossier Builder (`sruth/ciandlithe` Phase 10).

Writes strictly inside gitignored `stedding/dlithe_vault/representation_packs/domains/`:
  1. `01_MEDICAL_MALPRACTICE_HSE_AND_NI_HSC_DOSSIER.md` (+ `sar_foi_packets/`)
  2. `02_EDUCATIONAL_MALPRACTICE_QUB_AND_NUIG_DOSSIER.md` (+ `sar_foi_packets/`)
  3. `03_BANGOR_CASTLE_COURT_13_BELFAST_RD_56_DUFFERIN_DOSSIER.md`
  4. `04_NIHE_HOMELESSNESS_LICENSEE_AND_DDA_S21D_DOSSIER.md`
  5. `05_ERIC_CASE_GALWAY_LONDON_BELFAST_DUAL_TRACK_DOSSIER.md`
  6. `FIVE-DOMAIN-EXECUTIVE-PRIORITY-ROADMAP.md`

Enforces `osint_ceiling_enforced = True`, `analyst_review_required = True`, and
`automated_submission_allowed = False`.
"""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from .private_case_engine import DEFAULT_PRIVATE_CASES_DB


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def _case_counts(con: duckdb.DuckDBPyConnection, case_id: str) -> dict[str, int]:
    art = con.execute(
        "SELECT COUNT(*) FROM ciandlithe_private.case_evidence_artifacts WHERE case_id = ?",
        [case_id],
    ).fetchone()
    sp = 0
    if _table_exists(con, "ciandlithe_private", "case_multimodal_spans"):
        r = con.execute(
            "SELECT COUNT(*) FROM ciandlithe_private.case_multimodal_spans WHERE case_id = ?",
            [case_id],
        ).fetchone()
        sp = int(r[0]) if r else 0
    em = con.execute(
        "SELECT COUNT(*) FROM ciandlithe_private.case_email_chronology WHERE case_id = ?",
        [case_id],
    ).fetchone()
    return {
        "artifacts": int(art[0]) if art else 0,
        "spans": sp,
        "email_turns": int(em[0]) if em else 0,
    }


def build_five_domain_master_dossiers(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    *,
    output_root: Path | None = None,
) -> dict[str, Any]:
    """Generate all 5 domain master dossiers + executive roadmap inside `stedding/`."""
    dom_dir = output_root or (db_path.parent / "representation_packs" / "domains")
    sar_dir = dom_dir / "sar_foi_packets"
    dom_dir.mkdir(parents=True, exist_ok=True)
    sar_dir.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(UTC).isoformat()

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        has_standing = _table_exists(con, "ciandlithe_private", "domain_standing_and_claims")
        has_msgs = _table_exists(con, "ciandlithe_private", "case_messaging_chronology")
        has_alerts = _table_exists(con, "ciandlithe_private", "domain_safeguarding_and_limitation_alerts")

        hse = _case_counts(con, "roi_hse_clinical_negligence_and_family_iatrogenic_harm")
        nihsc = _case_counts(con, "ni_hsc_rvh_bch_clinical_malpractice")
        qub = _case_counts(con, "qub_equality_act_nipso")
        nuig = _case_counts(con, "uog_dean_of_students_and_mgo")
        dkit = _case_counts(con, "dkit_equal_status_ombudsman")
        cp = _case_counts(con, "bangor_castle_park_medical_redress")
        bfr = _case_counts(con, "bangor_13_belfast_road")
        duf = _case_counts(con, "bangor_56_dufferin_avenue")
        bms = _case_counts(con, "bangor_shared_tenancy_and_council")
        nihe = _case_counts(con, "belfast_nihe_homelessness_intimidation")
        eric = _case_counts(con, "eric_employer_breach")

        hse_standing = (
            dict(
                con.execute(
                    "SELECT standing_lane, COUNT(*) FROM ciandlithe_private.domain_standing_and_claims "
                    "WHERE case_id = 'roi_hse_clinical_negligence_and_family_iatrogenic_harm' GROUP BY standing_lane"
                ).fetchall()
            )
            if has_standing
            else {}
        )
        eric_standing = (
            dict(
                con.execute(
                    "SELECT standing_lane, COUNT(*) FROM ciandlithe_private.domain_standing_and_claims "
                    "WHERE case_id = 'eric_employer_breach' GROUP BY standing_lane"
                ).fetchall()
            )
            if has_standing
            else {}
        )
        eric_msgs = (
            dict(
                con.execute(
                    "SELECT track_isolation, COUNT(*) FROM ciandlithe_private.case_messaging_chronology "
                    "WHERE case_id = 'eric_employer_breach' GROUP BY track_isolation"
                ).fetchall()
            )
            if has_msgs
            else {}
        )
        alert_rows = (
            con.execute(
                "SELECT severity, alert_code, case_id, message "
                "FROM ciandlithe_private.domain_safeguarding_and_limitation_alerts ORDER BY severity, alert_code"
            ).fetchall()
            if has_alerts
            else []
        )

        d1 = (
            "# Domain 1 — Medical Malpractice (`HSE` ROI & `NI HSC` / RVH / BCH / Castle Park)\n\n"
            f"> Generated: `{now_iso}` | `analyst_review_required = True` | `automated_submission_allowed = False`\n\n"
            "## Footprint\n"
            f"- `roi_hse_clinical_negligence_and_family_iatrogenic_harm` (`EUR`): `{hse['artifacts']}` artifacts · `{hse['spans']}` spans\n"
            f"- `ni_hsc_rvh_bch_clinical_malpractice` (`GBP`): `{nihsc['artifacts']}` artifacts · `{nihsc['spans']}` spans\n"
            f"- `bangor_castle_park_medical_redress` (`GBP`): `{cp['artifacts']}` artifacts · `{cp['spans']}` spans\n\n"
            "## Mandatory ROI HSE Standing Split\n"
            f"- **Sub-Track 1A (`CLAIMANT_DIRECT`)**: `{hse_standing.get('CLAIMANT_DIRECT', 0)}` exhibits — direct HSE/Claddagh/psychiatric care, GDPR Art. 16 & FOI s. 9 rectification.\n"
            f"- **Sub-Track 1B (`FAMILY_SIBLING_ADM_2015`)**: `{hse_standing.get('FAMILY_SIBLING_ADM_2015', 0)}` exhibits — sibling/family `2017–2026` misdiagnosis & harm (requires independent plaintiff standing or *Assisted Decision-Making (Capacity) Act 2015* authorisation).\n\n"
            "## Critical Statutory Gates\n"
            "- **PIAB Act 2003 s. 3(d)**: ROI clinical negligence is **EXEMPT** from PIAB — filing Form A does **NOT** pause the strict **2-year** limitation clock.\n"
            "- **Cooke v Cronin `[1999] IESC 54`**: Obtain an independent consultant liability/causation report under *Dunne* `[1989] IR 91` BEFORE issuing a High Court PI Summons.\n"
            "- **NI HSC (`GBP`)**: 3-year *Limitation (NI) Order 1989* (Art. 7 DoK / Arts. 48–50 incapacity); NIPSO *2016 c. 4 (N.I.)* clinical-judgment review does NOT pause civil court clocks.\n"
        )

        d2 = (
            "# Domain 2 — Educational Malpractice (`QUB` & `NUIG / University of Galway`)\n\n"
            f"> Generated: `{now_iso}` | `analyst_review_required = True` | `automated_submission_allowed = False`\n\n"
            "## Footprint\n"
            f"- `uog_dean_of_students_and_mgo` (`EUR`): `{nuig['artifacts']}` artifacts · `{nuig['spans']}` spans · `{nuig['email_turns']}` email turns\n"
            f"- `qub_equality_act_nipso` (`GBP`): `{qub['artifacts']}` artifacts · `{qub['spans']}` spans · `{qub['email_turns']}` email turns\n"
            f"- `dkit_equal_status_ombudsman` (`EUR`): `{dkit['artifacts']}` artifacts · `{dkit['spans']}` spans · `{dkit['email_turns']}` email turns\n\n"
            "## Key Tracks & Deadlines\n"
            "- **NUIG / UoG (`EUR`)**: *Equal Status Acts 2000–2018* (**2-mo Form ES.1** / **6-mo WRC**), `QA611` & PSA `INT:2025:0305`, *Ombudsman (Amendment) Act 2012* (`OMB-152443-V2W8R5`), **3-mo High Court Order 84 Judicial Review** for unlawful suspension/withdrawal, and longitudinal `2017–2024` LENS Needs Assessment crosswalk.\n"
            "- **QUB (`GBP`)**: *SENDO 2005* & *DDA 1995 (NI)* (**6-mo County Court**; NEVER *Equality Act 2010*!), *PID (NI) Order 1998* whistleblower retaliation, RVH/BCH/QUB statement contradiction audit, and NIPSO non-stay rule.\n"
        )

        d3 = (
            "# Domain 3 — Bangor Cluster (`Castle Park / Castle Court`, `13 Belfast Road`, `56 Dufferin Avenue`)\n\n"
            f"> Generated: `{now_iso}` | `analyst_review_required = True` | `automated_submission_allowed = False`\n\n"
            "## Footprint (Full `.docx` & Extensionless Spans Included)\n"
            f"- `bangor_castle_park_medical_redress`: `{cp['artifacts']}` artifacts · `{cp['spans']}` spans\n"
            f"- `bangor_13_belfast_road`: `{bfr['artifacts']}` artifacts · `{bfr['spans']}` spans\n"
            f"- `bangor_56_dufferin_avenue`: `{duf['artifacts']}` artifacts · `{duf['spans']}` spans\n"
            f"- `bangor_shared_tenancy_and_council`: `{bms['artifacts']}` artifacts · `{bms['spans']}` spans\n\n"
            "## Cross-Link Spine\n"
            "- `Castle Park Medical / Castle Court` anchors the `BLIP-NI-2026-014` 3-compartment MCHP firewall (`1 Jan 2026`), EHR probity fork (`SPPG RO` vs `NIMDTA RO`), and DDA s. 25 `6m-1d` watchdog.\n"
            "- Clinical barriers (`COGNITIVE_REFLEX_EPILEPSY`, `UNILATERAL_HEARING_LOSS_VOLUME`, `CPTSD`) corroborate *talem qualem* causation and auxiliary-aid bedroom speech protections across `13 Belfast Road` and `56 Dufferin Avenue`.\n"
            "- Track B sealed holds (food tampering / stalking / s. 5(3) false police reports) remain quarantined from Track A civil bundles.\n"
        )

        d4 = (
            "# Domain 4 — NIHE Homelessness, HMO Licensee Noise/Speech Defense & `DDA 1995 s. 21D`\n\n"
            f"> Generated: `{now_iso}` | `analyst_review_required = True` | `automated_submission_allowed = False`\n\n"
            "## Footprint\n"
            f"- `belfast_nihe_homelessness_intimidation` (`GBP`): `{nihe['artifacts']}` artifacts (`nihe.pdf` 10 pp. + `university_quarter_housing_ltd`) · `{nihe['spans']}` spans\n\n"
            "## Core Statutory Positions (`nihe.pdf` Baseline)\n"
            "1. **Environmental Health vs NIHE Housing Action**: Only Environmental Health verifies statutory *Noise Act 1996* (`34 dBA` night) offences; NIHE holds separate HMO licensee management powers.\n"
            "2. **Acoustic Speech-to-Text Auxiliary-Aid Defense**: Conversational speech (`55–60 dBA` at 1 m) attenuated across standard separating walls (`50–55 dB` SRI) falls below nuisance thresholds and is protected auxiliary-aid use under **DDA 1995 (NI)**.\n"
            "3. **Strict 21-Day Statutory Clocks**: *Housing (NI) Order 1988* **Art. 11A** internal review (`21 days`) & **Art. 11B** NI County Court appeal on point of law (`21 days`); Order 53 JR (`3 mo` promptness).\n"
            "4. **`nihe.pdf` p. 7 Instagram Archiving Guard**: Keep HMO incident recordings preserved with SHA-256 in private vault and archived OFF public Instagram feeds.\n"
        )

        d5 = (
            "# Domain 5 — Cross-Border `eric_case` (Galway / London / Belfast Dual-Track Dossier)\n\n"
            f"> Generated: `{now_iso}` | `analyst_review_required = True` | `automated_submission_allowed = False`\n\n"
            "## Footprint (Post Span Re-Keying)\n"
            f"- `eric_employer_breach`: `{eric['artifacts']}` artifacts · `{eric['spans']}` spans (re-keyed from `case_eric_case`!)\n"
            f"- **Standing / Sub-Track Split**: `CIVIL_CONTRACT_QUANTUM_MERUIT={eric_standing.get('CIVIL_CONTRACT_QUANTUM_MERUIT', 0)}` · "
            f"`CRIMINAL_HOLD_AND_HARASSMENT_REVIEW={eric_standing.get('CRIMINAL_HOLD_AND_HARASSMENT_REVIEW', 0)}` · "
            f"`SHARED_FACT={eric_standing.get('SHARED_FACT', 0)}`\n"
            f"- **Parsed Messaging Chronology (`case_messaging_chronology`)**: `CRIMINAL_HOLD={eric_msgs.get('CRIMINAL_HOLD', 0)}` · "
            f"`CIVIL_CONTRACT_QUANTUM_MERUIT={eric_msgs.get('CIVIL_CONTRACT_QUANTUM_MERUIT', 0)}` · "
            f"`SHARED_FACT={eric_msgs.get('SHARED_FACT', 0)}`\n\n"
            "## Part I — Track B (`CRIMINAL_HOLD`, Primary Safety & Remote Belfast → Met / Garda)\n"
            "- Maintain **ZERO direct contact** with the respondent while criminal matters remain open.\n"
            "- Submit unaltered SHA-256 WhatsApp / Telegram / `.opus` threat exhibits remotely to the **Metropolitan Police** tied to your existing Crime Reference Number (E&W *OAPA 1861* s. 16 / *PHA 1997* s. 4 / Victims' Code; remote victim liaison via PSNI in Belfast) and separately to **An Garda Síochána** for Galway incidents (*NFOAPA 1997* ss. 5, 10).\n\n"
            "## Part II — Track A1 & A2 Civil Forum Triage (Galway vs London vs Belfast)\n"
            "- **England & Wales (London conduct)**: *PHA 1997* s. 3 carries a **6-year** limitation (*Limitation Act 1980* s. 27AB), vs **3 years** standalone PI and **6 years** contract (s. 5).\n"
            "- **Republic of Ireland (Galway conduct)**: Strict **2-year** PI limit (*1991 Act* s. 3) vs **6-year** contract / *quantum meruit* (*1957 Act* s. 11).\n"
            "- **Cross-Border Enforcement**: Post-July 2025 UK ↔ EU/Ireland civil judgment recognition uses the **Hague Judgments Convention 2019**.\n"
            "- **Worldwide Freezing Order (*Mareva*) Caution**: Extraordinary remedy requiring strict proof of personally owned assets, objective dissipation risk, and a **cross-undertaking in damages** carrying severe adverse-cost exposure. Do NOT treat litigation as guaranteed recovery; take independent counsel advice on Track A2 (`evidence_of_verbal_contract_sharing_work`) merits first.\n"
        )

        # SAR / FOI Starter Packets
        (sar_dir / "hse_claddagh_gdpr_foi_s9.md").write_text(
            "# Draft SAR / FOI s. 9 Packet — HSE & Primary Care (ROI)\n\n"
            "Request complete clinical records, prescribing histories, and audit logs under **GDPR Art. 15** and reserve **Art. 16** / **FOI Act 2014 s. 9** rectification. Keep Sub-Track 1A direct requests separate from any Sub-Track 1B request lacking ADM Act 2015 / plaintiff authorisation.\n",
            encoding="utf-8",
        )
        (sar_dir / "belfast_rvh_bch_castle_park_sar.md").write_text(
            "# Draft UK GDPR Art. 15 SAR — Belfast Trust (RVH / BCH) & Castle Park Medical\n\n"
            "Demand unredacted clinical notes and EHR access audit logs citing **DPA 2018 Sch. 2 Pt. 3 para. 17** (health data test overriding clinician name redaction).\n",
            encoding="utf-8",
        )
        (sar_dir / "qub_dpa2018_sar_and_pid_hold.md").write_text(
            "# Draft DPA 2018 SAR & Litigation Hold — Queen's University Belfast\n\n"
            "Preserve all whistleblower intake/refusal records, RVH/BCH correspondence, and student accommodation records under **DPA 2018** / **UK GDPR Art. 15**. Cite **SENDO 2005** / **DDA 1995 (NI)** (never *Equality Act 2010*).\n",
            encoding="utf-8",
        )
        (sar_dir / "nuig_gdpr_art15_and_foi2014_pack.md").write_text(
            "# Draft GDPR Art. 15 & FOI 2014 Request — University of Galway (NUIG)\n\n"
            "Request all records relating to `QA611`, PSA `INT:2025:0305`, suspension/withdrawal notices, MGO refusal, and LENS accommodation compliance.\n",
            encoding="utf-8",
        )

        (dom_dir / "01_MEDICAL_MALPRACTICE_HSE_AND_NI_HSC_DOSSIER.md").write_text(d1, encoding="utf-8")
        (dom_dir / "02_EDUCATIONAL_MALPRACTICE_QUB_AND_NUIG_DOSSIER.md").write_text(d2, encoding="utf-8")
        (dom_dir / "03_BANGOR_CASTLE_COURT_13_BELFAST_RD_56_DUFFERIN_DOSSIER.md").write_text(d3, encoding="utf-8")
        (dom_dir / "04_NIHE_HOMELESSNESS_LICENSEE_AND_DDA_S21D_DOSSIER.md").write_text(d4, encoding="utf-8")
        (dom_dir / "05_ERIC_CASE_GALWAY_LONDON_BELFAST_DUAL_TRACK_DOSSIER.md").write_text(d5, encoding="utf-8")

        road_lines = [
            "# Five-Domain Executive Priority Roadmap (`sruth/ciandlithe` Phase 10)\n",
            f"> Generated: `{now_iso}` | **Zone-B `PRIVATE_VAULT` (gitignored)** | `analyst_review_required = True` | `automated_submission_allowed = False`\n",
            "| Severity | Alert Code | Case ID | Action Summary |",
            "| --- | --- | --- | --- |",
        ]
        for sev, code, cid, msg in alert_rows:
            road_lines.append(f"| `{sev}` | `{code}` | `{cid}` | {msg} |")
        (dom_dir / "FIVE-DOMAIN-EXECUTIVE-PRIORITY-ROADMAP.md").write_text("\n".join(road_lines) + "\n", encoding="utf-8")

        return {
            "ok": True,
            "output_dir": str(dom_dir),
            "dossiers_written": 5,
            "sar_packets_written": 4,
            "roadmap_path": str(dom_dir / "FIVE-DOMAIN-EXECUTIVE-PRIORITY-ROADMAP.md"),
            "counts": {
                "hse": hse,
                "ni_hsc_rvh": nihsc,
                "qub": qub,
                "nuig": nuig,
                "dkit": dkit,
                "castle_park": cp,
                "belfast_road": bfr,
                "dufferin_avenue": duf,
                "bangor_master": bms,
                "nihe": nihe,
                "eric_case": eric,
            },
            "clearance_zone": "PRIVATE_VAULT",
            "zero_cloud_calls": True,
        }
    finally:
        con.close()


__all__ = ["build_five_domain_master_dossiers"]
