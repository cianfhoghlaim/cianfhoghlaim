"""Zero-Egress Private Legal, Email-Chronology & Disability Case-Study Engine (`sruth/ciandlithe`).

Processes strictly local `ClearanceZone.PRIVATE_VAULT` evidence in:
  - `stedding/dlithe_vault/private_case_evidence/` (University of Galway Dean of Students
    email chronology + MGO/Ombudsman, DkIT, QUB, UCL, Ombudsman Ireland, and sibling folders)
  - `stedding/dlithe_vault/health/` & `stedding/new_disability_allowance_application/`
  - Cross-linked `leabharlann/gemini_deep_research/{law,medical}/` + `stedding/deep_research/gdrive_exports/`

Hard Security & Privacy Invariants:
  1. ZERO external cloud LLM API calls — optional VLM/LLM analysis hits ONLY local Tier-3
     Unsloth Studio Gemma 4 (`http://127.0.0.1:8888/v1/chat/completions`), with rich
     deterministic fallback when `:8888` is offline.
  2. NEVER mutates `leabharlann/` or legacy `university_of_galway/case_pipeline/` (imports
     existing October `case_pipeline/` manifests/labels strictly read-only).
  3. Persists all structured tables into `stedding/dlithe_vault/ciandlithe_private_cases.duckdb`.
  4. Hard-enforces `osint_ceiling_enforced = True`, `analyst_review_required = True`, and
     `clearance_zone = "PRIVATE_VAULT"`.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import pymupdf as fitz
from cianfhoghlaim.dlt_common.modality_substrate import (
    ArtifactModality,
    compute_sha256,
    detect_modality,
)
from dlt_sources.local.email_correspondence import (
    CASE_REF_REGEX,
    STATUTORY_AND_PROCEDURAL_PATTERNS,
    parse_eml_file,
    parse_mbox_file,
    parse_printed_email_pdf,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
DEV_ROOT = REPO_ROOT.parent
DEFAULT_STEDDING_ROOT = Path(os.environ.get("CIANFHOGHLAIM_STEDDING_ROOT", str(DEV_ROOT / "stedding")))
DEFAULT_DLITHE_VAULT_ROOT = DEFAULT_STEDDING_ROOT / "dlithe_vault"
DEFAULT_PRIVATE_CASES_DB = DEFAULT_DLITHE_VAULT_ROOT / "ciandlithe_private_cases.duckdb"
DEFAULT_LEABHARLANN_DR = DEV_ROOT / "leabharlann" / "gemini_deep_research"
DEFAULT_GDRIVE_DR = DEFAULT_STEDDING_ROOT / "deep_research" / "gdrive_exports"
DEFAULT_UNSLOTH_LOCAL_URL = os.environ.get("UNSLOTH_LOCAL_URL", "http://127.0.0.1:8888/v1/chat/completions")

PRUNED_DIR_NAMES = frozenset(
    {".venv", "venv", "__pycache__", "node_modules", ".git", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
)
_SKIP_DIR_NAMES = PRUNED_DIR_NAMES | frozenset({"website_backup_showing_allowed_applicants"})
_SUPPORTED_EXTS = frozenset(
    {
        ".pdf",
        ".docx",
        ".doc",
        ".odt",
        ".md",
        ".txt",
        ".html",
        ".eml",
        ".mbox",
        ".png",
        ".jpg",
        ".jpeg",
        ".heic",
        ".webp",
        ".gif",
        ".mov",
        ".mp4",
        ".m4a",
        ".opus",
        ".csv",
        ".xlsx",
        ".json",
        ".jsonl",
        ".parquet",
    }
)
_HTML_EXTS = frozenset({".html"})
_STRUCTURED_DATA_EXTS = frozenset({".csv", ".xlsx", ".json", ".jsonl", ".parquet"})
_VISUAL_AV_EXTS = frozenset({".png", ".jpg", ".jpeg", ".heic", ".webp", ".gif", ".mov", ".mp4", ".m4a", ".opus"})
_EMAIL_EXTS = frozenset({".eml", ".mbox"})


LEGACY_CASE_ID_ALIASES: dict[str, str] = {
    "belfast_castle_park": "bangor_castle_park_medical_redress",
    "belfast_dufferin_avenue": "bangor_56_dufferin_avenue",
    "belfast_bangor_repo_tracked": "bangor_shared_tenancy_and_council",
}

# Maps auto-discovered shadow `case_*` and legacy `belfast_*` IDs to canonical Phase 10 IDs
SHADOW_CASE_REKEY_MAP: dict[str, str] = {
    "case_eric_case": "eric_employer_breach",
    "case_belfast": "qub_equality_act_nipso",
    "case_nihe": "belfast_nihe_homelessness_intimidation",
    "case_willow_park": "willow_park_case",
    "case_little_collins": "little_collins_case",
    "case_bangor_repo_tracked": "bangor_shared_tenancy_and_council",
    "case_fleetops_discriminatory_dismissal_uni_affiliated_portershed_combined": "fleetops_portershed_discriminatory_dismissal",
    "case_bakersfield_met_police": "bakersfield_met_police",
    "belfast_castle_park": "bangor_castle_park_medical_redress",
    "belfast_dufferin_avenue": "bangor_56_dufferin_avenue",
    "belfast_bangor_repo_tracked": "bangor_shared_tenancy_and_council",
}

DOMAIN_PILLAR_CASE_MAP: dict[str, tuple[str, ...]] = {
    "medical_malpractice": (
        "roi_hse_clinical_negligence_and_family_iatrogenic_harm",
        "ni_hsc_rvh_bch_clinical_malpractice",
        "bangor_castle_park_medical_redress",
        "personal_disability_medical_dossier",
    ),
    "educational_malpractice": (
        "qub_equality_act_nipso",
        "uog_dean_of_students_and_mgo",
        "dkit_equal_status_ombudsman",
    ),
    "bangor_cluster": (
        "bangor_castle_park_medical_redress",
        "bangor_13_belfast_road",
        "bangor_56_dufferin_avenue",
        "bangor_shared_tenancy_and_council",
    ),
    "nihe_housing": (
        "belfast_nihe_homelessness_intimidation",
        "belfast_earlscourt_deposit_lockout_psni",
        "bangor_13_belfast_road",
        "bangor_56_dufferin_avenue",
    ),
    "cross_border_eric_threat_and_contract": (
        "eric_employer_breach",
    ),
}


def reconcile_canonical_catalog_and_spans(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Re-key orphaned spans/emails from shadow IDs to canonical IDs, cross-link RVH/PSNI exhibits & prune shadows."""
    rekeyed_spans = 0
    rekeyed_emails = 0
    pruned_catalog = 0
    cross_links_added = 0
    now_iso = datetime.now(UTC).isoformat()

    def _tbl(tname: str) -> bool:
        r = con.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema='ciandlithe_private' AND table_name=?",
            [tname],
        ).fetchone()
        return bool(r and r[0] > 0)

    spans_ok = _tbl("case_multimodal_spans")
    emails_ok = _tbl("case_email_chronology")
    arts_ok = _tbl("case_evidence_artifacts")
    av_ok = _tbl("case_av_forensic_inventory")

    for shadow_id, canonical_id in SHADOW_CASE_REKEY_MAP.items():
        if spans_ok:
            cnt = con.execute(
                "SELECT COUNT(*) FROM ciandlithe_private.case_multimodal_spans WHERE case_id = ?",
                [shadow_id],
            ).fetchone()
            n_spans = int(cnt[0]) if cnt else 0
            if n_spans > 0:
                con.execute(
                    "UPDATE ciandlithe_private.case_multimodal_spans SET case_id = ? WHERE case_id = ?",
                    [canonical_id, shadow_id],
                )
                rekeyed_spans += n_spans

        if emails_ok:
            ecnt = con.execute(
                "SELECT COUNT(*) FROM ciandlithe_private.case_email_chronology WHERE case_id = ?",
                [shadow_id],
            ).fetchone()
            n_em = int(ecnt[0]) if ecnt else 0
            if n_em > 0:
                con.execute(
                    "DELETE FROM ciandlithe_private.case_email_chronology WHERE case_id = ? "
                    "AND lower(source_file_name) IN ('swagger.html','index.html','user_invitation_template.html','invitation_email.html')",
                    [shadow_id],
                )
                con.execute(
                    "UPDATE ciandlithe_private.case_email_chronology SET case_id = ? WHERE case_id = ?",
                    [canonical_id, shadow_id],
                )
                rekeyed_emails += n_em

        if av_ok:
            con.execute(
                "UPDATE ciandlithe_private.case_av_forensic_inventory SET case_id = ? WHERE case_id = ?",
                [canonical_id, shadow_id],
            )

        canon_exists = con.execute(
            "SELECT COUNT(*) FROM ciandlithe_private.case_studies_catalog WHERE case_id = ?",
            [canonical_id],
        ).fetchone()
        shadow_exists = con.execute(
            "SELECT COUNT(*) FROM ciandlithe_private.case_studies_catalog WHERE case_id = ?",
            [shadow_id],
        ).fetchone()
        if canon_exists and canon_exists[0] > 0:
            if shadow_exists and shadow_exists[0] > 0:
                con.execute(
                    "DELETE FROM ciandlithe_private.case_studies_catalog WHERE case_id = ?",
                    [shadow_id],
                )
                pruned_catalog += 1
            if arts_ok:
                con.execute(
                    "DELETE FROM ciandlithe_private.case_evidence_artifacts WHERE case_id = ?",
                    [shadow_id],
                )

    # Cross-link September 2024 RVH TBI & PSNI threat exhibits to Earlscourt & NIHE
    if arts_ok:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS ciandlithe_private.case_cross_artifact_links (
                link_id VARCHAR PRIMARY KEY,
                source_case_id VARCHAR NOT NULL,
                source_kind VARCHAR NOT NULL,
                source_id VARCHAR NOT NULL,
                target_case_id VARCHAR NOT NULL,
                target_artifact_id VARCHAR NOT NULL,
                link_basis VARCHAR NOT NULL,
                confidence DOUBLE NOT NULL,
                created_at_utc VARCHAR NOT NULL
            )
            """
        )
        shared_rvh_psni = con.execute(
            "SELECT artifact_id, case_id, file_name FROM ciandlithe_private.case_evidence_artifacts "
            "WHERE lower(file_name) LIKE '%22_09_2024%' OR lower(file_name) LIKE '%22_09_24%' "
            "OR lower(file_name) LIKE '%psni_threat%' OR lower(file_name) LIKE '%racoon_eye%'"
        ).fetchall()
        for aid, src_cid, _fname in shared_rvh_psni:
            for tgt_cid in ("belfast_earlscourt_deposit_lockout_psni", "belfast_nihe_homelessness_intimidation"):
                if tgt_cid == src_cid:
                    continue
                lid = f"xlink_{hashlib.sha256(f'shared|{src_cid}|{tgt_cid}|{aid}'.encode('utf-8')).hexdigest()[:16]}"
                con.execute(
                    "INSERT OR REPLACE INTO ciandlithe_private.case_cross_artifact_links VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [lid, src_cid, "shared_vault_exhibit", aid, tgt_cid, aid, "rvh_tbi_and_psni_threat_corroboration", 0.98, now_iso],
                )
                cross_links_added += 1

    return {
        "rekeyed_spans": rekeyed_spans,
        "rekeyed_emails": rekeyed_emails,
        "pruned_shadow_catalog_rows": pruned_catalog,
        "cross_links_added": cross_links_added,
    }


def resolve_case_id_alias(case_id: str) -> str:
    """Resolve legacy pre-Phase-9 Belfast/Bangor case IDs to canonical Phase 9 IDs."""
    return LEGACY_CASE_ID_ALIASES.get(case_id, case_id)


def _is_extensionless_text_artifact(path: Path, *, max_bytes: int = 2 * 1024 * 1024) -> bool:
    """Return True if `path` has no suffix and is a readable UTF-8 plain-text note."""
    if path.suffix != "" or path.name.startswith("."):
        return False
    try:
        st = path.stat()
    except OSError:
        return False
    if st.st_size <= 0 or st.st_size > max_bytes:
        return False
    try:
        sample = path.read_bytes()[:8192]
    except OSError:
        return False
    if b"\x00" in sample:
        return False
    try:
        decoded = sample.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return any(ch.isalpha() for ch in decoded)


def _classify_artifact_modality(path: Path, *, text_sample: str = "") -> str:
    """Classify vault artifact modality cleanly across all supported extensions."""
    ext = path.suffix.lower()
    if ext in _HTML_EXTS:
        return "html_capture"
    if ext in _STRUCTURED_DATA_EXTS:
        return "structured_data"
    if ext in _EMAIL_EXTS:
        return ArtifactModality.EMAIL_CORRESPONDENCE.value
    if ext in _VISUAL_AV_EXTS:
        return ArtifactModality.VISUAL_AV_EXHIBIT.value
    if ext == "" and _is_extensionless_text_artifact(path):
        return "text_note"
    return detect_modality(path, text_sample=text_sample).value

# Primary curated case-study profiles covering all 15 `private_case_evidence` vault roots
CURATED_CASE_PROFILES: dict[str, dict[str, Any]] = {
    "belfast_earlscourt_deposit_lockout_psni": {
        "title": "56 Earlscourt Street (BT12 7AS) — Deposit Protection NI31001306, RVH TBI, Key Refusal & PSNI Threat",
        "jurisdiction": "UK-NIR",
        "umbrella_group": "belfast_ni_umbrella",
        "institution": "Private Landlord · TDS Northern Ireland · Royal Victoria Hospital (RVH) · PSNI · Belfast City Council",
        "statutes": [
            "Tenancy Deposit Schemes Regulations (NI) 2012",
            "Private Tenancies (NI) Order 2006 (as amended by Private Tenancies Act (NI) 2022)",
            "Rent (NI) Order 1978, Art. 54 (Unlawful Eviction & Harassment of Occupier)",
            "Housing (NI) Order 1988 (Homelessness & Intimidation / Threat-to-Life Duty)",
            "Limitation (NI) Order 1989 (Art. 7 Date of Knowledge & Arts. 48-50 Incapacity Review)",
        ],
        "rel_roots": ["private_case_evidence/belfast/earlscourt_street"],
        "dr_keywords": (
            "earlscourt",
            "deposit",
            "eviction",
            "tenancy",
            "psni",
            "northern_ireland_legal",
            "brain_damage",
            "tbi",
            "rvh",
        ),
        "summary": (
            "56 Earlscourt Street, Belfast BT12 7AS: TDS NI deposit account NI31001306 unilateral expiry notice (16 March 2025), "
            "pre-existing landlord dispute, September 2024 assault and RVH West Belfast TBI recovery, refusal to return/hand keys "
            "to hospital staff, and PSNI threat-to-life notification."
        ),
    },
    "qub_equality_act_nipso": {
        "title": "QUB Disability Advisor, Whistleblower Handling, RVH & NIPSO",
        "jurisdiction": "UK-NIR",
        "umbrella_group": "belfast_ni_umbrella",
        "institution": "Queen's University Belfast (QUB) · Royal Victoria Hospital (RVH) · NIPSO",
        "statutes": [
            "Disability Discrimination Act 1995 (NI as amended)",
            "Special Educational Needs and Disability (NI) Order 2005 (SENDO)",
            "Public Interest Disclosure (NI) Order 1998",
            "Public Services Ombudsman Act (NI) 2016 (non-stay of parallel private landlord claims)",
        ],
        "rel_roots": ["private_case_evidence/belfast/qub_disability_advisor_equality_act_breach"],
        "dr_keywords": ("qub", "northern_ireland_legal", "whistleblower", "medical_malpractice", "brain_damage"),
        "summary": "Cross-border Northern Ireland higher-education disability, whistleblower, RVH clinical, and NIPSO review chronology.",
    },
    "belfast_nihe_homelessness_intimidation": {
        "title": "NIHE Homelessness, Licensee Noise/Speech-to-Text Defense & DDA 1995 s. 21D (NI)",
        "jurisdiction": "UK-NIR",
        "umbrella_group": "belfast_ni_umbrella",
        "institution": "Northern Ireland Housing Executive (NIHE) · Ards & North Down BC · Belfast City Council · PSNI",
        "statutes": [
            "Housing (NI) Order 1988 (Part II: Arts. 5, 6B, 7-11, Art. 11A 21-day review, Art. 11B 21-day appeal)",
            "Disability Discrimination Act 1995 (NI as amended — ss. 19-21, 21B-21E, s. 21D(2)(b) justification burden)",
            "Noise Act 1996 (34 dBA night rule) & Clean Neighbourhoods and Environment Act (NI) 2011",
            "Public Services Ombudsman Act (NI) 2016",
        ],
        "rel_roots": [
            "private_case_evidence/nihe.pdf",
            "private_case_evidence/belfast/university_quarter_housing_ltd",
        ],
        "dr_keywords": ("nihe", "housing", "homeless", "intimidation", "northern_ireland_legal", "noise", "speech"),
        "summary": (
            "NIHE HMO/temporary-accommodation licensee review (nihe.pdf 10 pp.), 55-60 dBA speech-to-text "
            "auxiliary-aid defense, co-resident intimidation cross-mounted to Bangor (13 Belfast Rd / 56 Dufferin Ave), "
            "DDA 1995 s. 21D reasonable adjustments, and Instagram private-custody archiving safeguard."
        ),
    },
    "roi_hse_clinical_negligence_and_family_iatrogenic_harm": {
        "title": "ROI HSE Clinical / Psychiatric Negligence, Iatrogenic Harm & Family-Linked 2017-2026 Track",
        "jurisdiction": "IE",
        "umbrella_group": "medical_malpractice",
        "institution": "Health Service Executive (HSE) · Claddagh Medical · Medical Council · Mental Health Commission · State Claims Agency",
        "statutes": [
            "PIAB Act 2003, s. 3(d) (Clinical Negligence EXEMPT — PIAB does NOT pause 2-year clock!)",
            "Statute of Limitations (Amendment) Act 1991, ss. 2-3 (Strict 2-yr PI / Date of Knowledge) & 1957 Act s. 48",
            "Civil Liability and Courts Act 2004 (ss. 8, 14) & Dunne v National Maternity Hospital [1989] IR 91",
            "Cooke v Cronin [1999] IESC 54 (Mandatory independent expert report prior to issuing Summons)",
            "Assisted Decision-Making (Capacity) Act 2015 (Standing separation for sibling/family-linked track)",
            "GDPR Arts. 15/16 & Freedom of Information Act 2014 s. 9 (Medical record rectification)",
        ],
        "rel_roots": [
            "health/disability_allowance_application_26/hse",
            "health/disability_allowance_application_26/claddagh_medical",
            "health/disability_allowance_application_26/sar",
            "private_case_evidence/university_of_galway/brother_misdiagnosis_malpractice_grievous_bodily_harm_2017_2026.pdf",
        ],
        "dr_keywords": (
            "hse",
            "malpractice",
            "valproate",
            "olanzapine",
            "iatrogenic",
            "misdiagnosis",
            "psychiatr",
            "mental_health",
            "brain_damage",
            "claddagh",
        ),
        "summary": (
            "Dedicated ROI HSE medical malpractice profile split into Sub-Track 1A (CLAIMANT_DIRECT: direct "
            "HSE/Claddagh/psychiatric/GDPR Art. 16 & FOI s. 9 claims) and Sub-Track 1B (FAMILY_SIBLING_ADM_2015: "
            "sibling/family-linked 2017-2026 misdiagnosis & harm — separate standing/capacity review). PIAB s. 3(d) exempt."
        ),
    },
    "ni_hsc_rvh_bch_clinical_malpractice": {
        "title": "NI HSC / RVH / Belfast City Hospital Clinical Malpractice & Record-Integrity Track",
        "jurisdiction": "UK-NIR",
        "umbrella_group": "medical_malpractice",
        "institution": "Belfast Health & Social Care Trust (RVH / BCH) · DoH SPPG · NIPSO · GMC · RQIA",
        "statutes": [
            "Limitation (NI) Order 1989 (3-yr clinical negligence / Art. 7 Date of Knowledge & Arts. 48-50 incapacity)",
            "Public Services Ombudsman Act (NI) 2016 (ss. 15(2)(b), 16(2)(b) clinical judgment review)",
            "Disability Discrimination Act 1995 (NI extent + S.I. 2006/312 (N.I. 1))",
            "UK GDPR Arts. 12(3), 15(1), 16 & DPA 2018 Sch. 2 Pt. 3 para. 17",
        ],
        "rel_roots": [
            "health/disability_allowance_application_26/belfast",
            "private_case_evidence/belfast/qub_disability_advisor_equality_act_breach/belfast_city_hospital_lied_to_by_rvh_lied_to_by_qub.pdf",
        ],
        "dr_keywords": (
            "royal_victoria",
            "rvh",
            "belfast_city_hospital",
            "malpractice_belfast",
            "qub_royal_victoria",
            "northern_ireland_legal_and_medical",
            "tbi",
        ),
        "summary": (
            "Northern Ireland HSC secondary-care malpractice & record-integrity track (RVH / Belfast City Hospital), "
            "cross-linked to Bangor Castle Park / Castle Court primary care and QUB whistleblower chronology."
        ),
    },
    "bangor_castle_park_medical_redress": {
        "title": "Castle Park Medical (Castle Court), Bangor — NI GMS Primary Care, Reflex Epilepsy Refusal & DDA 1995 Redress",
        "jurisdiction": "UK-NIR",
        "umbrella_group": "bangor_ni_umbrella",
        "institution": "Castle Park Medical (Bangor) · DoH SPPG · BSO Medical Registrations · SEHSCT · NIMDTA · NIPSO · ICO · ECNI",
        "statutes": [
            "HPSS (General Medical Services Contracts) Regs (NI) 2004 (S.R. 2004/140 Regs 15(6)/(8), 18, 20, 26 & Sch. 5 paras 15, 17, 19-21, 32-37, 107)",
            "Health and Social Care Act (NI) 2022 (2022 c. 3) & S.R. 2022 No. 109",
            "HPSS (Primary Medical Services Performers Lists) Regs (NI) 2004 (S.R. 2004/149) & S.R. 2008/434, S.R. 2010/376",
            "Medical Profession (Responsible Officers) Regs (NI) 2010 (S.R. 2010/222 — SPPG vs NIMDTA RO)",
            "Disability Discrimination Act 1995 (NI extent + S.I. 2006/312 (N.I. 1) ss.19-21, 21B-21E, 25, 28, 55-58, Sch. 3 para. 6(1))",
            "Public Services Ombudsman Act (NI) 2016 (2016 c. 4 ss.8, 15(2)(b), 16(2)(b), 21, 26, 52-53) & 1 Jan 2026 HSC MCHP",
            "UK GDPR Arts. 12(3), 15(1), 16, 19 & Data Protection Act 2018 (ss.165, 167, 204-205, Sch. 2 Pt. 3 para. 17)",
            "Human Medicines Regs 2012 (S.I. 2012/1916 Reg. 225 & Sch. 23 para. 4)",
            "Social Security (Medical Evidence) Regs (NI) 1976 (S.R. 1976/175 reg. 2(1)(b)) & S.R. 2019 No. 77 CTA Convention",
        ],
        "rel_roots": ["private_case_evidence/belfast/castle_park"],
        "dr_keywords": (
            "castle_park",
            "castle park",
            "castle court",
            "ni healthcare redress",
            "mchp",
            "sppg",
            "nimdta",
            "nipso",
            "reflex epilepsy",
            "emis",
            "gms",
            "bso",
            "hsc",
            "bangor",
        ),
        "summary": (
            "BLIP-NI-2026-014 baseline case for Castle Park Medical, Bangor: Double-Bind GMS breach, "
            "witnessed acute reflex-epilepsy refusal, UK GDPR/DPA 2018 Sch. 2 para. 17 EHR audit-log probity fork "
            "(SPPG vs NIMDTA RO), 3-compartment MCHP firewall (1 Jan 2026), DDA 1995 s. 25 6m-1d watchdog, "
            "and cross-border CTA welfare/NIHE unblocking."
        ),
    },
    "bangor_13_belfast_road": {
        "title": "13 Belfast Road, Bangor — Shared-Accommodation Disability & Speech Harassment & Food-Tampering Hold",
        "jurisdiction": "UK-NIR",
        "umbrella_group": "bangor_ni_umbrella",
        "institution": "Private Landlord / Co-Occupant · Ards and North Down Borough Council · PSNI · Housing Rights NI",
        "statutes": [
            "Protection from Harassment (NI) Order 1997 (Arts. 3, 4, 5, 6)",
            "Disability Discrimination Act 1995 (NI as amended — auxiliary aid speech/accessibility use)",
            "Human Rights Act 1998 (Arts. 8 & 10)",
            "Offences Against the Person Act 1861 (ss.24, 42, 47 — Track B CRIMINAL_HOLD food interference)",
            "Private Tenancies (NI) Order 2006 / Act (NI) 2022",
        ],
        "rel_roots": ["private_case_evidence/belfast/belfast_road"],
        "dr_keywords": ("belfast road", "belfast_road", "bangor", "harassment", "accessibility", "speech", "epilepsy"),
        "summary": (
            "13 Belfast Road, Bangor (extensionless plain-text incident note rescued into intake): "
            "disability-targeted intimidation, bedroom speech/accessibility targeting, citizenship mocking, "
            "DARVO tactics, and kitchen food-tampering incident (Track B CRIMINAL_HOLD), cross-linked to "
            "Castle Park Medical clinical barriers."
        ),
    },
    "bangor_56_dufferin_avenue": {
        "title": "56 Dufferin Avenue, Bangor — Stalking, Acoustic/Noise Law, Hostility & Reflex Epilepsy Regression",
        "jurisdiction": "UK-NIR",
        "umbrella_group": "bangor_ni_umbrella",
        "institution": "Private Landlord / Letting Agent · Ards and North Down Borough Council · PSNI",
        "statutes": [
            "Protection from Stalking Act (NI) 2022",
            "Protection from Harassment (NI) Order 1997 (Arts. 4-6)",
            "Noise Act 1996 (34 dBA night rule) & Clean Neighbourhoods and Environment Act (NI) 2011",
            "Private Tenancies (NI) Order 2006 / Act (NI) 2022",
            "Tenancy Deposit Schemes Regulations (NI) 2012",
            "Rent (NI) Order 1978, Art. 54",
        ],
        "rel_roots": ["private_case_evidence/belfast/dufferin_avenue"],
        "dr_keywords": ("dufferin", "bangor", "stalking", "noise", "hate crime", "epilepsy", "cognitive damage"),
        "summary": (
            "56 Dufferin Avenue, Bangor (7 documentary exhibits): NI stalking legal data architecture, "
            "acoustic/noise threshold analysis, hostility and cognitive damage, hate-crime research, "
            "and trauma/epilepsy exacerbation cross-linked to Castle Park Medical records."
        ),
    },
    "bangor_shared_tenancy_and_council": {
        "title": "Bangor (Ards & North Down) — Shared Tenancy Harassment, Acoustic Law & LSANI Master Track",
        "jurisdiction": "UK-NIR",
        "umbrella_group": "bangor_ni_umbrella",
        "institution": "Ards and North Down Borough Council · LSANI · NIHE · PSNI / PPS NI · Housing Rights NI",
        "statutes": [
            "Protection from Harassment (NI) Order 1997 (Arts. 4-6)",
            "Noise Act 1996 & Clean Neighbourhoods and Environment Act (NI) 2011",
            "Defamation Act (NI) 2022",
            "Criminal Law Act (NI) 1967 s.5(3) (false police reporting — Track B CRIMINAL_HOLD)",
            "Private Tenancies (NI) Order 2006 / Act (NI) 2022",
            "Tenancy Deposit Schemes Regulations (NI) 2012",
        ],
        "rel_roots": ["private_case_evidence/belfast/bangor_repo_tracked"],
        "dr_keywords": ("bangor", "ards", "southwark", "darvo", "lsani", "tenancy", "northern_ireland_legal"),
        "summary": (
            "Master Bangor shared-tenancy legal framework: Southwark LBC v Mills common-law domestic speech, "
            "34 dBA night noise threshold, talem qualem C-PTSD/reflex-epilepsy causation, JSB NI Green Book (6th Ed.), "
            "Pillar II PSNI/PPS NI criminal-hold track, and Pillar III LSANI Reg. 34 legal aid."
        ),
    },
    "eric_employer_breach": {
        "title": "Eric Case — Employment, Disability Harm & Cross-Border NI/ROI Claims",
        "jurisdiction": "CROSS_BORDER_NI_ROI",
        "institution": "Former Employer · Former CEO (Personal Respondent) · OITFET / WRC",
        "statutes": [
            "Disability Discrimination Act 1995 (NI as amended, ss.57-58 personal liability)",
            "Protection from Harassment (NI) Order 1997",
            "Employment Equality Acts 1998-2015 (ROI cross-border comparator)",
            "Limitation (NI) Order 1989",
        ],
        "rel_roots": ["private_case_evidence/eric_case"],
        "dr_keywords": ("eric", "employer", "harassment", "dismissal", "disability", "tbi"),
        "summary": "Cross-border NI/ROI employment breach, harassment, and disability-exacerbation case evidence.",
    },
    "little_collins_case": {
        "title": "Little Collins — Correspondence & Regulatory Evidence",
        "jurisdiction": "IE",
        "institution": "Little Collins / Related Entities",
        "statutes": [
            "Equal Status Acts 2000-2018",
            "GDPR / Data Protection Act 2018",
            "Consumer / Civil Liability Review (ROI)",
        ],
        "rel_roots": ["private_case_evidence/little_collins"],
        "dr_keywords": ("collins", "galway", "gdpr", "consumer"),
        "summary": "Local vault evidence folder for the Little Collins matter.",
    },
    "uog_dean_of_students_and_mgo": {
        "title": "University of Galway — Dean of Students Email Chronology, PSA & MGO Refusal",
        "jurisdiction": "IE",
        "institution": "University of Galway (NUIG) · Dean of Students · School of Education (MGO) · Office of the Ombudsman",
        "statutes": [
            "Universities Act 1997",
            "Equal Status Acts 2000-2018 (Reasonable Accommodation)",
            "Disability Act 2005",
            "University of Galway QA611 Student Complaints Procedure",
            "GDPR / Data Protection Act 2018 (Art. 15 SAR)",
            "Ombudsman Act 1980-2012",
        ],
        "rel_roots": ["private_case_evidence/university_of_galway", "private_case_evidence/ombudsman_ireland"],
        "dr_keywords": (
            "university",
            "ombudsman",
            "campus_security",
            "student_rights",
            "data_request_for_university",
            "understate_disability",
            "tbi_c_ptsd",
            "navigating_t1d",
            "misdiagnosis_brain_damage",
        ),
        "summary": (
            "Consolidated chronological email & documentary evidence covering Dean of Students correspondence "
            "(44 PDFs + 1 DOCX), PSA INT:2025:0305, misdirected disciplinary proceedings, School of Education MGO "
            "refusals, Ombudsman OMB-152443-V2W8R5, and linked personal disability/neurological medical context."
        ),
    },
    "ombudsman_ireland_standalone": {
        "title": "Office of the Ombudsman (Ireland) — Administrative Review Archive",
        "jurisdiction": "IE",
        "institution": "Office of the Ombudsman (Ireland)",
        "statutes": [
            "Ombudsman Act 1980-2012",
            "Freedom of Information Act 2014",
            "GDPR / Data Protection Act 2018",
        ],
        "rel_roots": ["private_case_evidence/ombudsman_ireland"],
        "dr_keywords": ("ombudsman", "maladministration", "university", "disability"),
        "summary": "Standalone Office of the Ombudsman (Ireland) correspondence and determination archive.",
    },
    "ucl_dbs_statutory_deadlines": {
        "title": "UCL & DBS Department — Statutory Deadlines & Higher Education Compliance",
        "jurisdiction": "UK-ENG",
        "institution": "University College London (UCL) · Disclosure and Barring Service (DBS)",
        "statutes": ["Equality Act 2010 (UK)", "Police Act 1997 (Part V)", "UK GDPR / Data Protection Act 2018"],
        "rel_roots": ["private_case_evidence/ucl_dbs_department_statutory_deadlines_breach"],
        "dr_keywords": ("uk_security_job", "russell_group", "english_noise", "dual_citizenship"),
        "summary": "UCL and DBS statutory processing deadline correspondence and compliance timeline.",
    },
    "willow_park_case": {
        "title": "Willow Park — Residential Tenancy & Occupancy Evidence",
        "jurisdiction": "IE",
        "institution": "Landlord / Management / Residential Tenancies Board (RTB)",
        "statutes": [
            "Residential Tenancies Acts 2004-2024 (ROI)",
            "Equal Status Acts 2000-2018",
        ],
        "rel_roots": ["private_case_evidence/willow_park"],
        "dr_keywords": ("willow", "tenancy", "rtb", "deposit", "housing"),
        "summary": "Willow Park residential tenancy and correspondence archive.",
    },
    "fleetops_portershed_discriminatory_dismissal": {
        "title": "FleetOps / PorterShed — Discriminatory Dismissal (University-Affiliated)",
        "jurisdiction": "IE",
        "institution": "FleetOps · PorterShed · Workplace Relations Commission (WRC)",
        "statutes": [
            "Employment Equality Acts 1998-2015",
            "Unfair Dismissals Acts 1977-2015",
            "Disability Act 2005",
        ],
        "rel_roots": ["private_case_evidence/fleetops_discriminatory_dismissal_uni_affiliated_portershed_combined.pdf"],
        "dr_keywords": ("fleetops", "portershed", "dismissal", "disability", "wrc"),
        "summary": "Combined documentary record regarding FleetOps / PorterShed university-affiliated dismissal.",
    },
    "bakersfield_met_police": {
        "title": "Bakersfield / Metropolitan Police — Oversight & Criminal-Hold Records",
        "jurisdiction": "UK-ENG",
        "institution": "Metropolitan Police Service · IOPC",
        "statutes": [
            "Police Reform Act 2002 (IOPC)",
            "Human Rights Act 1998",
            "UK GDPR / Data Protection Act 2018",
        ],
        "rel_roots": ["private_case_evidence/bakersfield_met_police"],
        "dr_keywords": ("met_police", "bakersfield", "police", "threat", "iopc"),
        "summary": "Metropolitan Police / Bakersfield correspondence quarantined under dual-track criminal-hold review where applicable.",
    },
    "personal_disability_medical_dossier": {
        "title": "Personal Disability, Neurological/TBI, T1D, C-PTSD & DA/PIP Evidence Dossier",
        "jurisdiction": "IE / UK-NIR",
        "institution": "Department of Social Protection (DSP) · HSE · DfC PIP (NI) · NHS/HSC",
        "statutes": [
            "Social Welfare Consolidation Act 2005 (Disability Allowance)",
            "Disability Act 2005",
            "UNCRPD (Articles 12, 19, 24, 25)",
            "Equal Status Acts 2000-2018",
            "Welfare Reform (Northern Ireland) Order 2015 (PIP)",
        ],
        "rel_roots": ["health", "../new_disability_allowance_application"],
        "dr_keywords": (
            "disability",
            "t1d",
            "cptsd",
            "ptsd",
            "tbi",
            "valproate",
            "dsp_complaint",
            "medical_malpractice",
            "iatrogenic",
            "olanzapine",
            "misdiagnosis",
        ),
        "summary": (
            "Unified longitudinal disability & medical evidence archive (2015-2026) linking clinical records, "
            "Disability Allowance & PIP applications, and Gemini Deep Research on T1D autonomy, TBI/C-PTSD, "
            "and iatrogenic harm — providing objective medical context across all institutional case studies."
        ),
    },
    "dkit_equal_status_ombudsman": {
        "title": "DkIT Disability Advisor — Equal Status Act & Ombudsman (OMB-160020 / OMB-160075)",
        "jurisdiction": "IE",
        "institution": "Dundalk Institute of Technology (DkIT) · Office of the Ombudsman",
        "statutes": ["Equal Status Acts 2000-2018", "Disability Act 2005", "Ombudsman Act 1980-2012"],
        "rel_roots": ["private_case_evidence/dkit_disability_advisor_equal_status_act_breach"],
        "dr_keywords": ("university", "ombudsman", "disability", "data_request_for_university"),
        "summary": "Disability reasonable-accommodation correspondence, avoidable exam deferral evidence, and Ombudsman references.",
    },
}


def _init_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS ciandlithe_private")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_studies_catalog (
            case_id VARCHAR PRIMARY KEY,
            title VARCHAR NOT NULL,
            jurisdiction VARCHAR NOT NULL,
            institution VARCHAR NOT NULL,
            summary VARCHAR NOT NULL,
            statutes_json VARCHAR NOT NULL,
            artifact_count INTEGER NOT NULL,
            email_turn_count INTEGER NOT NULL,
            deep_research_link_count INTEGER NOT NULL,
            disability_link_count INTEGER NOT NULL,
            legacy_labels_imported INTEGER NOT NULL,
            clearance_zone VARCHAR NOT NULL,
            updated_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_evidence_artifacts (
            artifact_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            sub_folder VARCHAR NOT NULL,
            file_name VARCHAR NOT NULL,
            source_path VARCHAR NOT NULL,
            sha256 VARCHAR NOT NULL,
            modality VARCHAR NOT NULL,
            file_ext VARCHAR NOT NULL,
            file_size_bytes BIGINT NOT NULL,
            page_count INTEGER NOT NULL,
            case_references_json VARCHAR NOT NULL,
            procedural_tags_json VARCHAR NOT NULL,
            legacy_label VARCHAR NOT NULL,
            indexed_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_email_chronology (
            turn_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            artifact_id VARCHAR NOT NULL,
            sub_folder VARCHAR NOT NULL,
            source_path VARCHAR NOT NULL,
            source_file_name VARCHAR NOT NULL,
            source_format VARCHAR NOT NULL,
            turn_index INTEGER NOT NULL,
            thread_subject_norm VARCHAR NOT NULL,
            raw_subject VARCHAR NOT NULL,
            sender VARCHAR NOT NULL,
            sender_domain VARCHAR NOT NULL,
            recipients_json VARCHAR NOT NULL,
            sent_at_raw VARCHAR NOT NULL,
            sent_at_iso VARCHAR,
            body_excerpt VARCHAR NOT NULL,
            full_body_chars INTEGER NOT NULL,
            case_references_json VARCHAR NOT NULL,
            procedural_tags_json VARCHAR NOT NULL,
            is_institutional BOOLEAN NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_deep_research_links (
            link_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            research_title VARCHAR NOT NULL,
            research_file_name VARCHAR NOT NULL,
            research_path VARCHAR NOT NULL,
            source_origin VARCHAR NOT NULL,
            topic_folder VARCHAR NOT NULL,
            matched_keywords_json VARCHAR NOT NULL,
            relevance_score DOUBLE NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_hitl_annotations (
            annotation_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            artifact_id VARCHAR NOT NULL,
            verified_event_date VARCHAR NOT NULL,
            actor_role VARCHAR NOT NULL,
            breach_tags_json VARCHAR NOT NULL,
            disability_context_linked BOOLEAN NOT NULL,
            exhibit_priority VARCHAR NOT NULL,
            analyst_notes VARCHAR NOT NULL,
            updated_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_custody_ledger (
            custody_id VARCHAR PRIMARY KEY,
            artifact_id VARCHAR NOT NULL,
            sha256 VARCHAR NOT NULL,
            event_type VARCHAR NOT NULL,
            source_relpath VARCHAR NOT NULL,
            size_bytes BIGINT NOT NULL,
            prev_entry_hash VARCHAR NOT NULL,
            entry_hash VARCHAR NOT NULL,
            recorded_at_utc VARCHAR NOT NULL,
            actor_or_tool VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_artifact_sightings (
            sighting_id VARCHAR PRIMARY KEY,
            artifact_id VARCHAR NOT NULL,
            sha256 VARCHAR NOT NULL,
            case_id VARCHAR NOT NULL,
            sub_folder VARCHAR NOT NULL,
            source_path VARCHAR NOT NULL,
            file_size_bytes BIGINT NOT NULL,
            mtime_utc VARCHAR NOT NULL,
            is_live_on_disk BOOLEAN NOT NULL,
            is_duplicate_content BOOLEAN NOT NULL,
            first_seen_utc VARCHAR NOT NULL,
            last_seen_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_multimodal_spans (
            span_id VARCHAR PRIMARY KEY,
            artifact_id VARCHAR NOT NULL,
            case_id VARCHAR NOT NULL,
            sha256 VARCHAR NOT NULL,
            modality VARCHAR NOT NULL,
            page_number INTEGER,
            start_ms INTEGER,
            end_ms INTEGER,
            speaker_label VARCHAR,
            bbox_x0 DOUBLE,
            bbox_y0 DOUBLE,
            bbox_x1 DOUBLE,
            bbox_y1 DOUBLE,
            text_content VARCHAR,
            extraction_backend VARCHAR,
            confidence DOUBLE,
            is_ocr_required BOOLEAN,
            extracted_at_utc VARCHAR
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_local_llm_analyses (
            analysis_id VARCHAR PRIMARY KEY,
            artifact_id VARCHAR NOT NULL,
            case_id VARCHAR NOT NULL,
            jurisdiction_scope VARCHAR NOT NULL,
            track_isolation VARCHAR NOT NULL,
            privilege_class VARCHAR NOT NULL,
            poi_redaction_tier VARCHAR NOT NULL,
            safety_hold BOOLEAN NOT NULL,
            asserted_event_date_iso VARCHAR,
            actors_json VARCHAR NOT NULL,
            contradictions_json VARCHAR NOT NULL,
            green_book_or_jc_bracket_hint VARCHAR,
            model_client VARCHAR NOT NULL,
            status VARCHAR NOT NULL,
            statutory_guard_flags_json VARCHAR NOT NULL,
            osint_ceiling_enforced BOOLEAN NOT NULL,
            analyst_review_required BOOLEAN NOT NULL,
            raw_result_json VARCHAR NOT NULL,
            analyzed_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_entities_and_actors (
            entity_id VARCHAR PRIMARY KEY,
            analysis_id VARCHAR NOT NULL,
            artifact_id VARCHAR NOT NULL,
            case_id VARCHAR NOT NULL,
            actor_role VARCHAR NOT NULL,
            entity_label VARCHAR NOT NULL,
            pseudonym_token VARCHAR,
            safety_hold BOOLEAN NOT NULL,
            track_isolation VARCHAR NOT NULL,
            recorded_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_claim_elements (
            element_id VARCHAR PRIMARY KEY,
            analysis_id VARCHAR NOT NULL,
            artifact_id VARCHAR NOT NULL,
            case_id VARCHAR NOT NULL,
            jurisdiction VARCHAR NOT NULL,
            cause_of_action VARCHAR NOT NULL,
            legal_element VARCHAR NOT NULL,
            strength_score DOUBLE NOT NULL,
            rationale VARCHAR NOT NULL,
            span_anchors_json VARCHAR NOT NULL,
            statutory_guard_ok BOOLEAN NOT NULL,
            recorded_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_disability_harm_ledger (
            harm_id VARCHAR PRIMARY KEY,
            analysis_id VARCHAR NOT NULL,
            artifact_id VARCHAR NOT NULL,
            case_id VARCHAR NOT NULL,
            condition_domain VARCHAR NOT NULL,
            pre_conduct_baseline_summary VARCHAR NOT NULL,
            alleged_ceo_conduct_or_omission VARCHAR NOT NULL,
            post_conduct_exacerbation_delta VARCHAR NOT NULL,
            thin_skull_foreseeability_note VARCHAR NOT NULL,
            supporting_span_anchors_json VARCHAR NOT NULL,
            clinical_corroboration_level VARCHAR NOT NULL,
            analyst_review_required BOOLEAN NOT NULL,
            recorded_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_damages_ledger (
            damages_id VARCHAR PRIMARY KEY,
            analysis_id VARCHAR,
            artifact_id VARCHAR,
            case_id VARCHAR NOT NULL,
            jurisdiction VARCHAR NOT NULL,
            head_of_loss VARCHAR NOT NULL,
            bracket_source VARCHAR NOT NULL,
            currency VARCHAR NOT NULL,
            low_amount DOUBLE NOT NULL,
            high_amount DOUBLE NOT NULL,
            midpoint_amount DOUBLE NOT NULL,
            severity_band VARCHAR NOT NULL,
            reference_only BOOLEAN NOT NULL,
            analyst_review_required BOOLEAN NOT NULL,
            notes VARCHAR NOT NULL,
            recorded_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_deadlines_and_bundles (
            deadline_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            artifact_id VARCHAR,
            jurisdiction VARCHAR NOT NULL,
            cause_type VARCHAR NOT NULL,
            event_date_iso VARCHAR NOT NULL,
            date_of_knowledge_iso VARCHAR,
            limitation_expiry_iso VARCHAR NOT NULL,
            statute_authority VARCHAR NOT NULL,
            years_limit DOUBLE NOT NULL,
            stop_clock_note VARCHAR,
            track_isolation VARCHAR NOT NULL,
            bundle_part VARCHAR NOT NULL,
            is_expired BOOLEAN NOT NULL,
            analyst_review_required BOOLEAN NOT NULL,
            recorded_at_utc VARCHAR NOT NULL
        )
        """
    )


def upsert_multimodal_spans(
    con: duckdb.DuckDBPyConnection,
    spans: list[Any] | tuple[Any, ...],
) -> int:
    """Upsert multimodal span rows into `ciandlithe_private.case_multimodal_spans`.

    Accepts dicts or dataclasses/objects exposing the span column attributes.
    Returns the number of rows upserted.
    """
    if not spans:
        return 0
    _init_schema(con)
    columns = (
        "span_id",
        "artifact_id",
        "case_id",
        "sha256",
        "modality",
        "page_number",
        "start_ms",
        "end_ms",
        "speaker_label",
        "bbox_x0",
        "bbox_y0",
        "bbox_x1",
        "bbox_y1",
        "text_content",
        "extraction_backend",
        "confidence",
        "is_ocr_required",
        "extracted_at_utc",
    )
    now_iso = datetime.now(UTC).isoformat()
    rows: list[list[Any]] = []
    for item in spans:
        if isinstance(item, dict):
            row = [item.get(col) for col in columns]
        else:
            row = [getattr(item, col, None) for col in columns]
        if row[-1] is None:
            row[-1] = now_iso
        rows.append(row)

    placeholders = ", ".join("?" for _ in columns)
    col_sql = ", ".join(columns)
    con.executemany(
        f"INSERT OR REPLACE INTO ciandlithe_private.case_multimodal_spans ({col_sql}) VALUES ({placeholders})",
        rows,
    )
    return len(rows)


def _compute_custody_entry_hash(
    *,
    prev_entry_hash: str,
    artifact_id: str,
    sha256: str,
    event_type: str,
    source_relpath: str,
    size_bytes: int,
    recorded_at_utc: str,
    actor_or_tool: str,
) -> str:
    payload = "|".join(
        [
            prev_entry_hash,
            artifact_id,
            sha256,
            event_type,
            source_relpath,
            str(int(size_bytes)),
            recorded_at_utc,
            actor_or_tool,
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def record_custody_event(
    con: duckdb.DuckDBPyConnection,
    *,
    artifact_id: str,
    sha256: str,
    event_type: str,
    source_relpath: str,
    size_bytes: int,
    actor_or_tool: str = "private_case_engine",
    recorded_at_utc: str | None = None,
) -> dict[str, Any]:
    """Append a hash-chained custody event into `ciandlithe_private.case_custody_ledger`."""
    ts = recorded_at_utc or datetime.now(UTC).isoformat()
    row = con.execute(
        """
        SELECT entry_hash
        FROM ciandlithe_private.case_custody_ledger
        ORDER BY recorded_at_utc DESC, rowid DESC
        LIMIT 1
        """
    ).fetchone()
    prev_entry_hash = str(row[0]) if row else "GENESIS"
    entry_hash = _compute_custody_entry_hash(
        prev_entry_hash=prev_entry_hash,
        artifact_id=artifact_id,
        sha256=sha256,
        event_type=event_type,
        source_relpath=source_relpath,
        size_bytes=size_bytes,
        recorded_at_utc=ts,
        actor_or_tool=actor_or_tool,
    )
    custody_id = f"cst_{entry_hash[:16]}"
    con.execute(
        """
        INSERT INTO ciandlithe_private.case_custody_ledger
        (custody_id, artifact_id, sha256, event_type, source_relpath, size_bytes,
         prev_entry_hash, entry_hash, recorded_at_utc, actor_or_tool)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            custody_id,
            artifact_id,
            sha256,
            event_type,
            source_relpath,
            int(size_bytes),
            prev_entry_hash,
            entry_hash,
            ts,
            actor_or_tool,
        ],
    )
    return {
        "custody_id": custody_id,
        "artifact_id": artifact_id,
        "sha256": sha256,
        "event_type": event_type,
        "source_relpath": source_relpath,
        "size_bytes": int(size_bytes),
        "prev_entry_hash": prev_entry_hash,
        "entry_hash": entry_hash,
        "recorded_at_utc": ts,
        "actor_or_tool": actor_or_tool,
    }


def _upsert_artifact_sighting(
    con: duckdb.DuckDBPyConnection,
    *,
    artifact_id: str,
    sha256: str,
    case_id: str,
    sub_folder: str,
    source_path: str,
    file_size_bytes: int,
    mtime_utc: str,
    seen_at_utc: str,
) -> tuple[str, bool]:
    """Insert or refresh a sighting row in `ciandlithe_private.case_artifact_sightings`.

    Returns `(sighting_id, is_new_sighting)`.
    """
    sighting_id = f"sgt_{hashlib.sha256(f'{case_id}::{source_path}'.encode('utf-8')).hexdigest()[:16]}"
    existing = con.execute(
        "SELECT first_seen_utc FROM ciandlithe_private.case_artifact_sightings WHERE sighting_id = ?",
        [sighting_id],
    ).fetchone()
    if existing is None:
        con.execute(
            """
            INSERT INTO ciandlithe_private.case_artifact_sightings
            (sighting_id, artifact_id, sha256, case_id, sub_folder, source_path,
             file_size_bytes, mtime_utc, is_live_on_disk, is_duplicate_content,
             first_seen_utc, last_seen_utc)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, TRUE, FALSE, ?, ?)
            """,
            [
                sighting_id,
                artifact_id,
                sha256,
                case_id,
                sub_folder,
                source_path,
                int(file_size_bytes),
                mtime_utc,
                seen_at_utc,
                seen_at_utc,
            ],
        )
        return sighting_id, True

    con.execute(
        """
        UPDATE ciandlithe_private.case_artifact_sightings
        SET artifact_id = ?, sha256 = ?, sub_folder = ?, file_size_bytes = ?,
            mtime_utc = ?, is_live_on_disk = TRUE, last_seen_utc = ?
        WHERE sighting_id = ?
        """,
        [artifact_id, sha256, sub_folder, int(file_size_bytes), mtime_utc, seen_at_utc, sighting_id],
    )
    return sighting_id, False


def deduplicate_by_sha256(
    con: duckdb.DuckDBPyConnection,
    *,
    case_id: str | None = None,
) -> dict[str, Any]:
    """Mark byte-identical live sightings as `is_duplicate_content = TRUE` without deleting originals.

    The earliest-seen (tie-broken by `source_path`) sighting per `sha256` remains canonical
    (`is_duplicate_content = FALSE`).
    """
    where_sql = "WHERE is_live_on_disk = TRUE"
    params: list[Any] = []
    if case_id is not None:
        where_sql += " AND case_id = ?"
        params.append(case_id)

    rows = con.execute(
        f"""
        SELECT sighting_id, sha256
        FROM ciandlithe_private.case_artifact_sightings
        {where_sql}
        ORDER BY sha256, first_seen_utc ASC, source_path ASC
        """,
        params,
    ).fetchall()

    seen_hashes: set[str] = set()
    canonical_ids: list[str] = []
    duplicate_ids: list[str] = []
    for sighting_id, sha256 in rows:
        if sha256 in seen_hashes:
            duplicate_ids.append(str(sighting_id))
        else:
            seen_hashes.add(str(sha256))
            canonical_ids.append(str(sighting_id))

    if canonical_ids:
        con.executemany(
            "UPDATE ciandlithe_private.case_artifact_sightings SET is_duplicate_content = FALSE WHERE sighting_id = ?",
            [[sid] for sid in canonical_ids],
        )
    if duplicate_ids:
        con.executemany(
            "UPDATE ciandlithe_private.case_artifact_sightings SET is_duplicate_content = TRUE WHERE sighting_id = ?",
            [[sid] for sid in duplicate_ids],
        )

    return {
        "unique_hashes": len(seen_hashes),
        "canonical_sightings": len(canonical_ids),
        "duplicate_sightings_marked": len(duplicate_ids),
    }


def reconcile_stale_sightings(
    con: duckdb.DuckDBPyConnection,
    *,
    live_source_paths: set[str] | frozenset[str],
    case_id: str | None = None,
    actor_or_tool: str = "private_case_engine",
    recorded_at_utc: str | None = None,
) -> dict[str, Any]:
    """Mark live sightings absent from `live_source_paths` as `is_live_on_disk = FALSE`."""
    ts = recorded_at_utc or datetime.now(UTC).isoformat()
    where_sql = "WHERE is_live_on_disk = TRUE"
    params: list[Any] = []
    if case_id is not None:
        where_sql += " AND case_id = ?"
        params.append(case_id)

    rows = con.execute(
        f"""
        SELECT sighting_id, artifact_id, sha256, source_path, file_size_bytes
        FROM ciandlithe_private.case_artifact_sightings
        {where_sql}
        ORDER BY source_path ASC
        """,
        params,
    ).fetchall()

    stale_ids: list[str] = []
    for sighting_id, artifact_id, sha256, source_path, file_size_bytes in rows:
        if str(source_path) in live_source_paths:
            continue
        con.execute(
            """
            UPDATE ciandlithe_private.case_artifact_sightings
            SET is_live_on_disk = FALSE, last_seen_utc = ?
            WHERE sighting_id = ?
            """,
            [ts, sighting_id],
        )
        record_custody_event(
            con,
            artifact_id=str(artifact_id),
            sha256=str(sha256),
            event_type="STALE_PATH_RECONCILED",
            source_relpath=str(Path(str(source_path)).name),
            size_bytes=int(file_size_bytes),
            actor_or_tool=actor_or_tool,
            recorded_at_utc=ts,
        )
        stale_ids.append(str(sighting_id))

    return {
        "reconciled_count": len(stale_ids),
        "stale_sighting_ids": stale_ids,
    }


def _load_legacy_uog_case_pipeline_labels(vault_root: Path) -> dict[str, str]:
    """Read-only absorption of any existing October `case_pipeline/` email labels by filename/sha."""
    labels: dict[str, str] = {}
    cp_dir = vault_root / "private_case_evidence" / "university_of_galway" / "case_pipeline"
    if not cp_dir.is_dir():
        return labels
    for sub in ("60_labels_email", "10_manifest"):
        target = cp_dir / sub
        if not target.is_dir():
            continue
        for jf in sorted(target.glob("*.json")):
            try:
                data = json.loads(jf.read_text(encoding="utf-8", errors="replace"))
                if isinstance(data, list):
                    for row in data:
                        if isinstance(row, dict):
                            key = str(row.get("sha256") or row.get("file_name") or row.get("filename") or "")
                            val = str(row.get("label") or row.get("category") or row.get("tier") or "")
                            if key and val:
                                labels[key] = val
                elif isinstance(data, dict):
                    for k, v in data.items():
                        if isinstance(v, str):
                            labels[k] = v
            except Exception:
                continue
    return labels


def _discover_deep_research_files(
    leabharlann_dr: Path,
    gdrive_dr: Path,
) -> list[dict[str, str]]:
    files: list[dict[str, str]] = []
    if leabharlann_dr.is_dir():
        for p in sorted(leabharlann_dr.rglob("*")):
            if p.is_file() and p.suffix.lower() in {".pdf", ".md"} and p.name != "README.md":
                files.append(
                    {
                        "title": p.stem.replace("_", " ").strip(),
                        "file_name": p.name,
                        "path": str(p),
                        "origin": "leabharlann_corpus",
                        "topic": p.parent.name,
                    }
                )
    if gdrive_dr.is_dir():
        for p in sorted(gdrive_dr.rglob("*.md")):
            if p.is_file() and not p.name.startswith("."):
                files.append(
                    {
                        "title": p.stem.replace("_", " ").strip(),
                        "file_name": p.name,
                        "path": str(p),
                        "origin": "gdrive_gdoc_export",
                        "topic": "gdrive_exports",
                    }
                )
    return files


def _iter_case_files(roots: list[Path]) -> list[tuple[Path, str]]:
    found: list[tuple[Path, str]] = []
    for root in roots:
        if not root.exists():
            continue
        if root.is_file():
            if not root.name.startswith(".") and (
                root.suffix.lower() in _SUPPORTED_EXTS or _is_extensionless_text_artifact(root)
            ):
                found.append((root, root.parent.name))
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            # Prune dev-env and legacy pipeline directories in-place so their files are never scanned or hashed.
            dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_DIR_NAMES and d != "case_pipeline")
            current_dir = Path(dirpath)
            for fname in sorted(filenames):
                if fname.startswith("."):
                    continue
                p = current_dir / fname
                if p.suffix.lower() not in _SUPPORTED_EXTS and not _is_extensionless_text_artifact(p):
                    continue
                try:
                    rel = p.relative_to(root)
                    sub_folder = rel.parts[0] if len(rel.parts) > 1 else root.name
                except ValueError:
                    sub_folder = current_dir.name
                found.append((p, sub_folder))
    return found


def hydrate_private_case_studies(
    *,
    vault_root: Path = DEFAULT_DLITHE_VAULT_ROOT,
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    leabharlann_dr: Path = DEFAULT_LEABHARLANN_DR,
    gdrive_dr: Path = DEFAULT_GDRIVE_DR,
    include_sibling_folders: bool = True,
) -> dict[str, Any]:
    """Hydrate all private legal & disability case studies into `ciandlithe_private_cases.duckdb`."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(UTC).isoformat()

    legacy_labels = _load_legacy_uog_case_pipeline_labels(vault_root)
    dr_files = _discover_deep_research_files(leabharlann_dr, gdrive_dr)

    # Build full case map: curated primary cases + auto-discovered sibling folders
    cases_spec: dict[str, dict[str, Any]] = {k: dict(v) for k, v in CURATED_CASE_PROFILES.items()}
    claimed_dirs: set[Path] = set()
    for spec in cases_spec.values():
        for rel in spec["rel_roots"]:
            claimed_dirs.add((vault_root / rel).resolve())

    pce_root = vault_root / "private_case_evidence"
    if include_sibling_folders and pce_root.is_dir():
        for child in sorted(pce_root.iterdir()):
            if child.name.startswith(".") or child.resolve() in claimed_dirs:
                continue
            slug = f"case_{re.sub(r'[^a-z0-9]+', '_', child.stem.lower()).strip('_')}"
            if slug in cases_spec:
                continue
            cases_spec[slug] = {
                "title": child.stem.replace("_", " ").replace("-", " ").title(),
                "jurisdiction": "IE / UK-NIR",
                "institution": "Private Evidence Folder",
                "statutes": ["Irish & UK Statutory / Civil Evidence Review"],
                "rel_roots": [f"private_case_evidence/{child.name}"],
                "dr_keywords": tuple(w for w in re.split(r"[^a-z0-9]+", child.stem.lower()) if len(w) >= 4)[:6],
                "summary": f"Auto-indexed private case evidence folder `{child.name}` (strictly local air-gapped vault).",
            }

    con = duckdb.connect(str(db_path))
    _init_schema(con)

    total_artifacts = 0
    total_email_turns = 0
    total_dr_links = 0
    total_duplicates_marked = 0
    total_stale_reconciled = 0
    case_summaries: list[dict[str, Any]] = []

    try:
        for case_id, spec in cases_spec.items():
            roots = [(vault_root / rel).resolve() for rel in spec["rel_roots"]]
            files = _iter_case_files(roots)
            live_source_paths: set[str] = set()
            case_artifacts = 0
            case_turns = 0
            case_legacy_hits = 0

            for path, sub_folder in files:
                sha = compute_sha256(path)
                artifact_id = f"art_{hashlib.sha256(f'{case_id}::{sha}'.encode()).hexdigest()[:14]}"
                ext = path.suffix.lower()
                st = path.stat()
                size_bytes = st.st_size
                mtime_utc = datetime.fromtimestamp(st.st_mtime, tz=UTC).isoformat()
                try:
                    source_relpath = str(path.relative_to(vault_root))
                except ValueError:
                    source_relpath = path.name
                live_source_paths.add(str(path))
                page_count = 1
                sample_text = ""

                if ext == ".pdf":
                    try:
                        doc = fitz.open(str(path))
                        try:
                            page_count = len(doc)
                            sample_text = "\n".join(doc[i].get_text("text") for i in range(min(3, page_count)))
                        finally:
                            doc.close()
                    except Exception:
                        sample_text = ""

                modality = _classify_artifact_modality(path, text_sample=sample_text)
                # Force Dean of Students & Ombudsman correspondence PDFs into email reconstruction when headers exist
                is_email_candidate = (
                    modality == ArtifactModality.EMAIL_CORRESPONDENCE.value
                    or (ext == ".pdf" and ("dean_of_students" in sub_folder.lower() or "ombudsman" in sub_folder.lower() or "school_of_education" in sub_folder.lower()))
                )

                refs = sorted({m.group(0).upper() for m in CASE_REF_REGEX.finditer(f"{path.name}\n{sample_text}")})
                tags = [
                    label
                    for pat, label in STATUTORY_AND_PROCEDURAL_PATTERNS
                    if re.search(pat, f"{path.name}\n{sample_text}", re.IGNORECASE)
                ]
                leg_label = legacy_labels.get(sha) or legacy_labels.get(path.name) or ""
                if leg_label:
                    case_legacy_hits += 1

                con.execute(
                    "INSERT OR REPLACE INTO ciandlithe_private.case_evidence_artifacts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [
                        artifact_id,
                        case_id,
                        sub_folder,
                        path.name,
                        str(path),
                        sha,
                        modality,
                        ext,
                        size_bytes,
                        page_count,
                        json.dumps(refs),
                        json.dumps(tags),
                        leg_label,
                        now_iso,
                    ],
                )
                _, is_new_sighting = _upsert_artifact_sighting(
                    con,
                    artifact_id=artifact_id,
                    sha256=sha,
                    case_id=case_id,
                    sub_folder=sub_folder,
                    source_path=str(path),
                    file_size_bytes=size_bytes,
                    mtime_utc=mtime_utc,
                    seen_at_utc=now_iso,
                )
                if is_new_sighting:
                    record_custody_event(
                        con,
                        artifact_id=artifact_id,
                        sha256=sha,
                        event_type="INTAKE_SIGHTING",
                        source_relpath=source_relpath,
                        size_bytes=size_bytes,
                        actor_or_tool="private_case_engine",
                        recorded_at_utc=now_iso,
                    )
                case_artifacts += 1
                total_artifacts += 1

                # Reconstruct chronological email turns
                turns = []
                if ext == ".eml":
                    turns = parse_eml_file(path)
                elif ext == ".mbox":
                    turns = parse_mbox_file(path, limit=200)
                elif ext == ".pdf" and is_email_candidate:
                    try:
                        turns = parse_printed_email_pdf(path)
                    except Exception:
                        turns = []

                for t in turns:
                    con.execute(
                        "INSERT OR REPLACE INTO ciandlithe_private.case_email_chronology VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        [
                            f"{case_id}::{t.turn_id}",
                            case_id,
                            artifact_id,
                            sub_folder,
                            t.source_path,
                            t.source_file_name,
                            t.source_format,
                            int(t.turn_index),
                            t.thread_subject_norm,
                            t.raw_subject,
                            t.sender,
                            t.sender_domain,
                            json.dumps(t.recipients),
                            t.sent_at_raw,
                            t.sent_at_iso,
                            t.body_excerpt,
                            int(t.full_body_chars),
                            json.dumps(t.case_references),
                            json.dumps(t.procedural_tags),
                            bool(t.is_institutional),
                        ],
                    )
                    case_turns += 1
                    total_email_turns += 1

            # Cross-link Gemini Deep Research documents (leabharlann + gdrive_exports)
            kw_tuple = tuple(spec.get("dr_keywords") or ())
            case_dr = 0
            for dr in dr_files:
                hay = f"{dr['file_name']} {dr['title']} {dr['topic']}".lower()
                matched = [k for k in kw_tuple if k in hay]
                if not matched:
                    continue
                score = round(min(1.0, 0.45 + 0.18 * len(matched)), 2)
                dr_path = dr["path"]
                lid = f"drl_{hashlib.sha256(f'{case_id}::{dr_path}'.encode()).hexdigest()[:14]}"
                con.execute(
                    "INSERT OR REPLACE INTO ciandlithe_private.case_deep_research_links VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [
                        lid,
                        case_id,
                        dr["title"],
                        dr["file_name"],
                        dr["path"],
                        dr["origin"],
                        dr["topic"],
                        json.dumps(matched),
                        score,
                    ],
                )
                case_dr += 1
                total_dr_links += 1

            disability_links = (
                len([d for d in dr_files if any(k in d["file_name"].lower() for k in ("disability", "t1d", "cptsd", "tbi"))])
                if case_id in {"uog_dean_of_students_and_mgo", "personal_disability_medical_dossier", "dkit_equal_status_ombudsman", "qub_equality_act_nipso"}
                else 0
            )

            con.execute(
                "INSERT OR REPLACE INTO ciandlithe_private.case_studies_catalog VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    case_id,
                    spec["title"],
                    spec["jurisdiction"],
                    spec["institution"],
                    spec["summary"],
                    json.dumps(spec["statutes"]),
                    case_artifacts,
                    case_turns,
                    case_dr,
                    disability_links,
                    case_legacy_hits,
                    "PRIVATE_VAULT",
                    now_iso,
                ],
            )
            stale_res = reconcile_stale_sightings(
                con,
                live_source_paths=live_source_paths,
                case_id=case_id,
                recorded_at_utc=now_iso,
            )
            dedup_res = deduplicate_by_sha256(con, case_id=case_id)
            total_stale_reconciled += int(stale_res["reconciled_count"])
            total_duplicates_marked += int(dedup_res["duplicate_sightings_marked"])

            case_summaries.append(
                {
                    "case_id": case_id,
                    "title": spec["title"],
                    "artifacts": case_artifacts,
                    "email_turns": case_turns,
                    "deep_research_links": case_dr,
                    "legacy_labels_imported": case_legacy_hits,
                    "duplicate_sightings_marked": int(dedup_res["duplicate_sightings_marked"]),
                    "stale_sightings_reconciled": int(stale_res["reconciled_count"]),
                }
            )
        reconcile_res = reconcile_canonical_catalog_and_spans(con)
    finally:
        con.close()

    return {
        "ok": True,
        "clearance_zone": "PRIVATE_VAULT",
        "osint_ceiling_enforced": True,
        "analyst_review_required": True,
        "zero_cloud_llm_calls": True,
        "duckdb_path": str(db_path),
        "cases_indexed": len(case_summaries),
        "total_artifacts": total_artifacts,
        "total_email_turns": total_email_turns,
        "total_deep_research_links": total_dr_links,
        "duplicate_sightings_marked": total_duplicates_marked,
        "stale_sightings_reconciled": total_stale_reconciled,
        "reconcile_shadow_spans": reconcile_res,
        "cases": case_summaries,
    }


def list_private_case_studies(db_path: Path = DEFAULT_PRIVATE_CASES_DB) -> dict[str, Any]:
    if not db_path.is_file():
        hydrate_private_case_studies(db_path=db_path)
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        rows = con.execute(
            """
            SELECT case_id, title, jurisdiction, institution, summary, statutes_json,
                   artifact_count, email_turn_count, deep_research_link_count,
                   disability_link_count, legacy_labels_imported, clearance_zone, updated_at_utc
            FROM ciandlithe_private.case_studies_catalog
            ORDER BY
                CASE case_id
                    WHEN 'uog_dean_of_students_and_mgo' THEN 0
                    WHEN 'personal_disability_medical_dossier' THEN 1
                    WHEN 'dkit_equal_status_ombudsman' THEN 2
                    WHEN 'qub_equality_act_nipso' THEN 3
                    WHEN 'ucl_dbs_statutory_deadlines' THEN 4
                    ELSE 10
                END,
                artifact_count DESC
            """
        ).fetchall()
    finally:
        con.close()

    items = [
        {
            "case_id": r[0],
            "title": r[1],
            "jurisdiction": r[2],
            "institution": r[3],
            "summary": r[4],
            "statutes": json.loads(r[5]),
            "artifact_count": int(r[6]),
            "email_turn_count": int(r[7]),
            "deep_research_link_count": int(r[8]),
            "disability_link_count": int(r[9]),
            "legacy_labels_imported": int(r[10]),
            "clearance_zone": r[11],
            "updated_at_utc": r[12],
        }
        for r in rows
    ]
    return {
        "ok": True,
        "clearance_zone": "PRIVATE_VAULT",
        "osint_ceiling_enforced": True,
        "total_cases": len(items),
        "cases": items,
    }


def get_private_case_detail(
    case_id: str = "uog_dean_of_students_and_mgo",
    *,
    modality: str | None = None,
    sub_folder: str | None = None,
    search: str | None = None,
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
) -> dict[str, Any]:
    if not db_path.is_file():
        hydrate_private_case_studies(db_path=db_path)
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        meta = con.execute(
            "SELECT case_id, title, jurisdiction, institution, summary, statutes_json, artifact_count, email_turn_count, deep_research_link_count FROM ciandlithe_private.case_studies_catalog WHERE case_id = ?",
            [case_id],
        ).fetchone()
        if not meta:
            return {"ok": False, "error": f"Unknown case_id: {case_id}"}

        art_sql = "SELECT artifact_id, sub_folder, file_name, source_path, modality, file_ext, file_size_bytes, page_count, case_references_json, procedural_tags_json, legacy_label FROM ciandlithe_private.case_evidence_artifacts WHERE case_id = ?"
        params: list[Any] = [case_id]
        if modality and modality != "all":
            art_sql += " AND modality = ?"
            params.append(modality)
        if sub_folder and sub_folder != "all":
            art_sql += " AND sub_folder = ?"
            params.append(sub_folder)
        if search:
            art_sql += " AND lower(file_name || ' ' || sub_folder || ' ' || case_references_json) LIKE ?"
            params.append(f"%{search.lower()}%")
        art_sql += " ORDER BY sub_folder, file_name LIMIT 250"
        artifacts = [
            {
                "artifact_id": r[0],
                "sub_folder": r[1],
                "file_name": r[2],
                "source_path": r[3],
                "modality": r[4],
                "file_ext": r[5],
                "file_size_bytes": int(r[6]),
                "page_count": int(r[7]),
                "case_references": json.loads(r[8]),
                "procedural_tags": json.loads(r[9]),
                "legacy_label": r[10],
            }
            for r in con.execute(art_sql, params).fetchall()
        ]

        turns = [
            {
                "turn_id": r[0],
                "artifact_id": r[1],
                "sub_folder": r[2],
                "source_path": r[3],
                "source_file_name": r[4],
                "source_format": r[5],
                "turn_index": int(r[6]),
                "thread_subject_norm": r[7],
                "raw_subject": r[8],
                "sender": r[9],
                "sender_domain": r[10],
                "recipients": json.loads(r[11]),
                "sent_at_raw": r[12],
                "sent_at_iso": r[13],
                "body_excerpt": r[14],
                "case_references": json.loads(r[15]),
                "procedural_tags": json.loads(r[16]),
                "is_institutional": bool(r[17]),
            }
            for r in con.execute(
                """
                SELECT turn_id, artifact_id, sub_folder, source_path, source_file_name, source_format,
                       turn_index, thread_subject_norm, raw_subject, sender, sender_domain, recipients_json,
                       sent_at_raw, sent_at_iso, body_excerpt, case_references_json, procedural_tags_json, is_institutional
                FROM ciandlithe_private.case_email_chronology
                WHERE case_id = ?
                ORDER BY COALESCE(sent_at_iso, '9999-12-31'), source_file_name, turn_index
                LIMIT 300
                """,
                [case_id],
            ).fetchall()
        ]

        dr_links = [
            {
                "link_id": r[0],
                "research_title": r[1],
                "research_file_name": r[2],
                "research_path": r[3],
                "source_origin": r[4],
                "topic_folder": r[5],
                "matched_keywords": json.loads(r[6]),
                "relevance_score": float(r[7]),
            }
            for r in con.execute(
                """
                SELECT link_id, research_title, research_file_name, research_path,
                       source_origin, topic_folder, matched_keywords_json, relevance_score
                FROM ciandlithe_private.case_deep_research_links
                WHERE case_id = ?
                ORDER BY relevance_score DESC, research_title
                LIMIT 60
                """,
                [case_id],
            ).fetchall()
        ]

        annotations = [
            {
                "annotation_id": r[0],
                "artifact_id": r[1],
                "verified_event_date": r[2],
                "actor_role": r[3],
                "breach_tags": json.loads(r[4]),
                "disability_context_linked": bool(r[5]),
                "exhibit_priority": r[6],
                "analyst_notes": r[7],
                "updated_at_utc": r[8],
            }
            for r in con.execute(
                """
                SELECT annotation_id, artifact_id, verified_event_date, actor_role,
                       breach_tags_json, disability_context_linked, exhibit_priority,
                       analyst_notes, updated_at_utc
                FROM ciandlithe_private.case_hitl_annotations
                WHERE case_id = ?
                ORDER BY updated_at_utc DESC
                """,
                [case_id],
            ).fetchall()
        ]

        sub_folders = [
            r[0]
            for r in con.execute(
                "SELECT DISTINCT sub_folder FROM ciandlithe_private.case_evidence_artifacts WHERE case_id = ? ORDER BY 1",
                [case_id],
            ).fetchall()
        ]
    finally:
        con.close()

    return {
        "ok": True,
        "clearance_zone": "PRIVATE_VAULT",
        "osint_ceiling_enforced": True,
        "analyst_review_required": True,
        "case": {
            "case_id": meta[0],
            "title": meta[1],
            "jurisdiction": meta[2],
            "institution": meta[3],
            "summary": meta[4],
            "statutes": json.loads(meta[5]),
            "artifact_count": int(meta[6]),
            "email_turn_count": int(meta[7]),
            "deep_research_link_count": int(meta[8]),
        },
        "sub_folders": sub_folders,
        "artifacts": artifacts,
        "email_chronology": turns,
        "deep_research_links": dr_links,
        "annotations": annotations,
    }


def save_case_hitl_annotation(
    *,
    case_id: str,
    artifact_id: str,
    verified_event_date: str = "",
    actor_role: str = "",
    breach_tags: list[str] | None = None,
    disability_context_linked: bool = False,
    exhibit_priority: str = "standard",
    analyst_notes: str = "",
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
) -> dict[str, Any]:
    con = duckdb.connect(str(db_path))
    _init_schema(con)
    now_iso = datetime.now(UTC).isoformat()
    ann_id = f"ann_{hashlib.sha256(f'{case_id}::{artifact_id}'.encode()).hexdigest()[:14]}"
    try:
        con.execute(
            "INSERT OR REPLACE INTO ciandlithe_private.case_hitl_annotations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                ann_id,
                case_id,
                artifact_id,
                verified_event_date.strip(),
                actor_role.strip(),
                json.dumps(breach_tags or []),
                bool(disability_context_linked),
                exhibit_priority,
                analyst_notes.strip(),
                now_iso,
            ],
        )
    finally:
        con.close()
    return {"ok": True, "annotation_id": ann_id, "updated_at_utc": now_iso}


def analyze_case_artifact_local(
    *,
    case_id: str,
    artifact_id: str,
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
) -> dict[str, Any]:
    """Run 100% local Tier-3 Unsloth Gemma 4 (:8888) or deterministic analysis on a single vault exhibit."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        row = con.execute(
            "SELECT file_name, source_path, modality, case_references_json, procedural_tags_json FROM ciandlithe_private.case_evidence_artifacts WHERE case_id = ? AND artifact_id = ?",
            [case_id, artifact_id],
        ).fetchone()
    finally:
        con.close()
    if not row:
        return {"ok": False, "error": "Artifact not found"}

    file_name, source_path, modality, refs_j, tags_j = row
    text = ""
    p = Path(source_path)
    if p.suffix.lower() == ".pdf" and p.is_file():
        doc = fitz.open(str(p))
        try:
            text = "\n".join(doc[i].get_text("text") for i in range(min(4, len(doc))))[:3500]
        finally:
            doc.close()

    backend = "deterministic_local"
    local_summary = (
        f"Local deterministic review of `{file_name}` ({modality}). "
        f"Detected refs: {json.loads(refs_j) or ['none']}; procedural/statutory flags: {json.loads(tags_j) or ['general correspondence']}."
    )

    # Strictly local Tier-3 Unsloth Gemma 4 (:8888) ONLY — never cloud!
    if DEFAULT_UNSLOTH_LOCAL_URL.startswith(("http://127.0.0.1:", "http://localhost:")):
        try:
            req_body = json.dumps(
                {
                    "model": "unsloth/gemma-4-26B-A4B-it-GGUF",
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are an air-gapped legal & disability evidence analyst. Summarize key dates, actors, and procedural fairness / reasonable-accommodation issues in 4 concise bullet points. Do not invent facts.",
                        },
                        {"role": "user", "content": f"File: {file_name}\n\n{text[:2500]}"},
                    ],
                    "max_tokens": 280,
                    "temperature": 0.1,
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                DEFAULT_UNSLOTH_LOCAL_URL,
                data=req_body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                parsed = json.loads(resp.read().decode("utf-8"))
                content = parsed["choices"][0]["message"]["content"]
                if content:
                    local_summary = content.strip()
                    backend = "local_unsloth_gemma4_8888"
        except Exception:
            pass

    return {
        "ok": True,
        "zero_egress_verified": True,
        "backend": backend,
        "case_id": case_id,
        "artifact_id": artifact_id,
        "file_name": file_name,
        "case_references": json.loads(refs_j),
        "procedural_tags": json.loads(tags_j),
        "analysis_summary": local_summary,
        "analyst_review_required": True,
    }


def export_case_evidence_schedule(
    *,
    case_id: str,
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Export a chronological Schedule of Evidence Markdown + JSON strictly into `stedding/dlithe_vault/schedules/`."""
    detail = get_private_case_detail(case_id=case_id, db_path=db_path)
    if not detail.get("ok"):
        return detail

    out_dir = output_dir or (DEFAULT_DLITHE_VAULT_ROOT / "schedules")
    out_dir.mkdir(parents=True, exist_ok=True)
    case_meta = detail["case"]
    md_lines = [
        f"# Schedule of Evidence — {case_meta['title']}",
        "",
        f"- **Case ID**: `{case_id}`",
        f"- **Jurisdiction**: {case_meta['jurisdiction']}",
        f"- **Institution(s)**: {case_meta['institution']}",
        "- **Clearance**: `PRIVATE_VAULT` (Zero-Egress Local Air-Gapped Vault · Analyst Review Required)",
        f"- **Generated**: {datetime.now(UTC).isoformat()}",
        "",
        "## Statutory & Procedural Framework",
        *[f"- {s}" for s in case_meta["statutes"]],
        "",
        "## Chronological Email & Correspondence Schedule",
        "| Date (ISO) | Source Exhibit | Sender | Subject | Case Refs | Statutory / Procedural Flags |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for t in detail["email_chronology"][:150]:
        dt = (t["sent_at_iso"] or t["sent_at_raw"] or "Undated")[:16]
        refs = ", ".join(t["case_references"]) or "-"
        tags = ", ".join(t["procedural_tags"][:2]) or "-"
        subj = t["thread_subject_norm"].replace("|", "/")[:70]
        sender = t["sender"].replace("|", "/")[:45]
        md_lines.append(f"| {dt} | `{t['source_file_name']}` | {sender} | {subj} | {refs} | {tags} |")

    md_lines += [
        "",
        "## Linked Gemini Deep Research Context",
        *[
            f"- **{d['research_title']}** (`{d['source_origin']}` · matched: `{', '.join(d['matched_keywords'])}`)"
            for d in detail["deep_research_links"][:25]
        ],
    ]

    md_path = out_dir / f"{case_id}_schedule_of_evidence.md"
    json_path = out_dir / f"{case_id}_schedule_of_evidence.json"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    json_path.write_text(json.dumps(detail, indent=2), encoding="utf-8")
    return {
        "ok": True,
        "case_id": case_id,
        "markdown_path": str(md_path),
        "json_path": str(json_path),
        "email_turns_exported": len(detail["email_chronology"]),
        "deep_research_links_exported": len(detail["deep_research_links"]),
    }


__all__ = [
    "CURATED_CASE_PROFILES",
    "DEFAULT_DLITHE_VAULT_ROOT",
    "DEFAULT_PRIVATE_CASES_DB",
    "PRUNED_DIR_NAMES",
    "analyze_case_artifact_local",
    "deduplicate_by_sha256",
    "export_case_evidence_schedule",
    "get_private_case_detail",
    "hydrate_private_case_studies",
    "list_private_case_studies",
    "reconcile_stale_sightings",
    "record_custody_event",
    "save_case_hitl_annotation",
    "upsert_multimodal_spans",
]
