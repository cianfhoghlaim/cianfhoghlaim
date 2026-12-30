"""Pure-Python, Zero-Egress NI / ROI / UK-ENG Litigation Reference Models (`sruth/ciandlithe`).

Provides versioned, deterministic, reference-only data & calculators for:
  1. Draft application processing steps & estimatory phase-by-phase timelines
     (`NI High Court KBD`, `NI County Court`, `NI OITFET`, `NIPSO`,
      `ROI High/Circuit Court`, `ROI PIAB`, `ROI WRC / Equal Status`,
      `UK-ENG County/High Court & ET`, `PSNI / PPS NI Referral`, `Garda / DPP Referral`).
  2. Indicative statutory maximum criminal convictions & ancillary orders
     (custodial maxima, fine ceilings, restraining/confiscation/disqualification orders).
  3. Indicative maximum civil rewards & damages ceilings (currency-locked:
     `GBP` for NI & UK-ENG, `EUR` for ROI — never silently mixed).

Hard Governance Invariants:
  - Every returned payload sets `reference_only = True`, `analyst_review_required = True`,
    and `automated_submission_allowed = False`.
  - UK `Equality Act 2010` is STRICTLY scoped to `UK-ENG` ONLY — NEVER used on `NI` tracks.
    Northern Ireland disability discrimination uses `Disability Discrimination Act 1995 (NI as amended)`.
  - Zero network calls, zero `stedding/` reads, zero automated court or police submissions.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .vault_labeler import (
    NI_GREEN_BOOK_6TH_ED_BRACKETS,
    ROI_JC_PI_GUIDELINES_BRACKETS,
    compute_limitation_deadlines,
    validate_ni_statutory_citation,
)

REFERENCE_MODEL_VERSION = "2026-12-28.v1"

# ---------------------------------------------------------------------------
# 1. Draft Application Processing Steps & Estimatory Timelines
# ---------------------------------------------------------------------------

APPLICATION_PROCEDURAL_TRACKS: dict[str, dict[str, Any]] = {
    "ni_high_court_kbd": {
        "track_id": "ni_high_court_kbd",
        "label": "NI High Court — King's Bench Division (Civil Damages)",
        "jurisdiction": "NI",
        "track_kind": "civil",
        "forum": "High Court of Justice in Northern Ireland (KBD), Royal Courts of Justice, Belfast",
        "currency": "GBP",
        "monetary_jurisdiction": "Unlimited (typically > £30,000)",
        "limitation_summary": "3 yrs PI / Art. 7 DoK; 6 yrs tort/contract; 1 yr defamation (Limitation (NI) Order 1989)",
        "key_statutes": [
            "Disability Discrimination Act 1995 (NI as amended, ss.57-58 personal CEO liability)",
            "Protection from Harassment (NI) Order 1997 (Arts. 3, 5, 5(6))",
            "Limitation (NI) Order 1989 (Arts. 4, 6, 7, 48, 50)",
            "Rules of the Court of Judicature (NI) 1980 (Orders 6, 18, 24, 25)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Pre-Action Evidence Audit & Medical Baseline",
                "action": "Verify SHA-256 custody ledger, reconcile chronology, obtain GP/consultant medical report linking alleged conduct to disability exacerbation (talem qualem / eggshell skull).",
                "forms_or_docs": ["Schedule of Exhibits", "Medical Causation Report", "Special Damages Voucher Log"],
                "statute_ref": "NI High Court Pre-Action Protocol (PI / Clinical / General)",
                "min_months": 1.0,
                "typical_months": 2.5,
                "max_months": 5.0,
                "gate_note": "Solicitor to verify Limitation (NI) Order 1989 Art. 7 Date of Knowledge immediately.",
            },
            {
                "step_no": 2,
                "phase": "Letter of Claim (Pre-Action Protocol)",
                "action": "Serve formal Letter of Claim detailing alleged breaches, disability context, loss heads, and request preservation of records (litigation hold).",
                "forms_or_docs": ["Draft Letter of Claim", "Litigation Hold Notice"],
                "statute_ref": "NI Pre-Action Protocol (typical 21-day acknowledgement / 3-mo investigation)",
                "min_months": 1.0,
                "typical_months": 3.0,
                "max_months": 4.0,
                "gate_note": "No automated sending — solicitor review & service required.",
            },
            {
                "step_no": 3,
                "phase": "Issue Writ of Summons & Statement of Claim",
                "action": "Issue Writ (RCJ Order 6) with general/special indorsement and serve Statement of Claim (Order 18) pleading facts, statutory causes, and relief.",
                "forms_or_docs": ["Writ of Summons (Order 6)", "Statement of Claim (Order 18)", "Court Fee Receipt"],
                "statute_ref": "RCJ (NI) 1980 Orders 6 & 18",
                "min_months": 0.5,
                "typical_months": 1.5,
                "max_months": 3.0,
                "gate_note": "Stops limitation clock upon Writ issue (verify service deadline).",
            },
            {
                "step_no": 4,
                "phase": "Appearance, Defence & Close of Pleadings",
                "action": "Defendant enters Memorandum of Appearance and serves Defence; optional Reply / Notice for Further & Better Particulars.",
                "forms_or_docs": ["Memorandum of Appearance", "Defence", "Notice for Particulars"],
                "statute_ref": "RCJ (NI) 1980 Orders 12 & 18",
                "min_months": 2.0,
                "typical_months": 4.0,
                "max_months": 7.0,
                "gate_note": "Watch for limitation / strike-out / jurisdiction objections.",
            },
            {
                "step_no": 5,
                "phase": "Discovery (RCJ Order 24 Part I / Part II)",
                "action": "Exchange List of Documents separating Part I (Disclosed, Bates-numbered) and Part II (Privileged: LPP / Litigation / Without Prejudice); inspect opponent discovery.",
                "forms_or_docs": ["Order 24 List of Documents (Part I & II)", "Bates Exhibit Bundle"],
                "statute_ref": "RCJ (NI) 1980 Order 24 (+ implied undertaking against collateral criminal use)",
                "min_months": 3.0,
                "typical_months": 6.0,
                "max_months": 12.0,
                "gate_note": "CRIMINAL_HOLD items MUST NOT leak into routine civil Part I without advice/order.",
            },
            {
                "step_no": 6,
                "phase": "Expert Reports, Setting Down & Mediation",
                "action": "Exchange medical/forensic/actuarial reports (Order 25), serve Notice of Setting Down, consider ADR/without-prejudice settlement negotiations.",
                "forms_or_docs": ["Order 25 Expert Schedule", "Updated Schedule of Loss", "Mediation Position Paper"],
                "statute_ref": "RCJ (NI) 1980 Order 25",
                "min_months": 3.0,
                "typical_months": 6.0,
                "max_months": 12.0,
                "gate_note": "Many civil damages claims resolve at this stage via negotiated settlement.",
            },
            {
                "step_no": 7,
                "phase": "Trial & Judgment / Enforcement",
                "action": "Prepare Core Trial Bundle, Counsel Brief, Witness Statements, attend hearing before KBD Judge; enforcement via EJO (NI) if required.",
                "forms_or_docs": ["Core Trial Bundle", "Counsel Brief", "Bill of Costs"],
                "statute_ref": "Judgments Enforcement (NI) Order 1981",
                "min_months": 3.0,
                "typical_months": 6.0,
                "max_months": 12.0,
                "gate_note": "Estimatory total duration depends heavily on Belfast RCJ listing backlog.",
            },
        ],
    },
    "ni_county_court": {
        "track_id": "ni_county_court",
        "label": "NI County Court (Civil Bill / DDA Part III Goods & Services)",
        "jurisdiction": "NI",
        "track_kind": "civil",
        "forum": "Northern Ireland County Court (Belfast / Down / regional division)",
        "currency": "GBP",
        "monetary_jurisdiction": "Up to £30,000 (general civil jurisdiction)",
        "limitation_summary": "6 mo DDA Part III goods/services/education; 3 yrs PI; 6 yrs general tort/contract",
        "key_statutes": [
            "Disability Discrimination Act 1995 (NI) Part III",
            "County Courts (NI) Order 1980",
            "Protection from Harassment (NI) Order 1997 (Art. 5 injunction)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Pre-Action Letter & Statutory Notice",
                "action": "Serve pre-action letter setting out disability adjustment request/breach, supporting exhibits, and remedy sought.",
                "forms_or_docs": ["Pre-Action Letter", "Evidence Summary"],
                "statute_ref": "NI County Court Rules / DDA 1995 Part III",
                "min_months": 0.5,
                "typical_months": 1.5,
                "max_months": 2.5,
                "gate_note": "Verify 6-month DDA Part III deadline immediately.",
            },
            {
                "step_no": 2,
                "phase": "Issue & Serve Civil Bill",
                "action": "File Civil Bill at County Court Office with prescribed fee and serve defendant.",
                "forms_or_docs": ["Civil Bill", "Certificate of Readiness"],
                "statute_ref": "County Court Rules (NI) 1981",
                "min_months": 0.5,
                "typical_months": 1.0,
                "max_months": 2.0,
                "gate_note": "Human solicitor/LIP filing only.",
            },
            {
                "step_no": 3,
                "phase": "Notice of Intention to Defend & Discovery",
                "action": "Defendant responds; exchange lists of documents, medical reports, and witness statements.",
                "forms_or_docs": ["Notice of Intention to Defend", "List of Documents", "Medical Reports"],
                "statute_ref": "County Court Rules (NI) 1981 Order 15",
                "min_months": 2.0,
                "typical_months": 4.0,
                "max_months": 7.0,
                "gate_note": "Keep CRIMINAL_HOLD strictly segregated.",
            },
            {
                "step_no": 4,
                "phase": "Hearing & Decree",
                "action": "Attend County Court hearing; Decree issued with costs order.",
                "forms_or_docs": ["Paginated Trial Bundle", "Schedule of Special Damages"],
                "statute_ref": "County Courts (NI) Order 1980",
                "min_months": 2.0,
                "typical_months": 4.0,
                "max_months": 8.0,
                "gate_note": "Appeal lies to High Court (typically 21 days).",
            },
        ],
    },
    "ni_tenancy_deposit_and_unlawful_eviction": {
        "track_id": "ni_tenancy_deposit_and_unlawful_eviction",
        "label": "NI Tenancy Deposit Escrow, Unlawful Eviction & NIHE Intimidation Track",
        "jurisdiction": "NI",
        "track_kind": "civil",
        "forum": "NI County Court / Belfast City Council Enforcement / TDS NI / NIHE",
        "currency": "GBP",
        "monetary_jurisdiction": "Up to £30,000 County Court (deposit return, unlawful eviction, special damages); higher claims in KBD",
        "limitation_summary": "6 yrs civil tort/contract (Limitation (NI) Order 1989); 3 yrs PI / Art. 7 DoK; NIPSO does NOT stay private landlord clocks",
        "key_statutes": [
            "Tenancy Deposit Schemes Regulations (NI) 2012",
            "Private Tenancies (NI) Order 2006 (as amended by Private Tenancies Act (NI) 2022)",
            "Rent (NI) Order 1978, Art. 54 (Unlawful Eviction & Harassment of Occupier)",
            "Housing (NI) Order 1988 (Part II Homelessness & Intimidation)",
            "Limitation (NI) Order 1989 (Art. 7 DoK & Arts. 48-50 Incapacity Review)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Deposit Escrow Audit & Evidence Preservation",
                "action": "Preserve TDS NI / scheme reference notices (e.g. NI31001306), tenancy agreement, rent ledger, hospital admission/recovery dates, key-refusal correspondence, and PSNI threat confirmation.",
                "forms_or_docs": ["TDS NI Notices & Dispute Correspondence", "RVH / Medical Recovery Timeline", "PSNI Reference (Redacted)"],
                "statute_ref": "Tenancy Deposit Schemes Regulations (NI) 2012",
                "min_months": 0.5,
                "typical_months": 1.5,
                "max_months": 3.0,
                "gate_note": "Verify whether dispute pre-dated unilateral scheme end; keep PSNI threat notices under CRIMINAL_HOLD.",
            },
            {
                "step_no": 2,
                "phase": "Local Council / Statutory Complaints & Pre-Action Notice",
                "action": "Submit factual referral for review to Belfast City Council private tenancy enforcement (where applicable) and serve Pre-Action Letter of Claim on landlord regarding deposit & unlawful eviction.",
                "forms_or_docs": ["Pre-Action Letter of Claim", "Schedule of Lost Belongings & Emergency Housing Costs"],
                "statute_ref": "Private Tenancies (NI) Order 2006 / Rent (NI) Order 1978 Art. 54",
                "min_months": 1.0,
                "typical_months": 2.0,
                "max_months": 4.0,
                "gate_note": "NIPSO investigation of QUB/NIHE does NOT pause limitation against a private landlord.",
            },
            {
                "step_no": 3,
                "phase": "NI County Court Civil Bill / High Court KBD (if > £30k)",
                "action": "Issue Civil Bill claiming deposit recovery, statutory unlawful eviction / harassment damages, and consequential housing/medical losses.",
                "forms_or_docs": ["Civil Bill", "Schedule of Loss", "Order 15 / Order 24 Exhibit List"],
                "statute_ref": "County Courts (NI) Order 1980 / Rent (NI) Order 1978 Art. 54",
                "min_months": 3.0,
                "typical_months": 6.0,
                "max_months": 12.0,
                "gate_note": "Human solicitor/LIP review & filing only; automated_submission_allowed = False.",
            },
            {
                "step_no": 4,
                "phase": "Hearing, Decree & Enforcement (EJO)",
                "action": "Attend hearing; if Decree granted and unpaid, enforce via Enforcement of Judgments Office (NI).",
                "forms_or_docs": ["Paginated Hearing Bundle", "EJO Application (Draft)"],
                "statute_ref": "Judgments Enforcement (NI) Order 1981",
                "min_months": 2.0,
                "typical_months": 4.0,
                "max_months": 9.0,
                "gate_note": "Currency strictly locked to GBP.",
            },
        ],
    },
    "ni_gms_primary_care_mchp_sppg_nipso": {
        "track_id": "ni_gms_primary_care_mchp_sppg_nipso",
        "label": "NI GMS Primary Care — 1 Jan 2026 MCHP, SPPG Para. 107, Performers RO & NIPSO Clinical Review",
        "jurisdiction": "NI",
        "track_kind": "civil",
        "forum": "Practice MCHP Stage 1/2 -> DoH SPPG (Honest Broker / Para. 107) / NIMDTA RO -> NIPSO",
        "currency": "GBP",
        "monetary_jurisdiction": "Remedial/Breach Notice, clinical redress & NIPSO ss.52-53 County Court relief",
        "limitation_summary": "Stage 1: 5 wd; Stage 2: 20 wd; NIPSO: 6 mo post-exhaustion (does NOT stay DDA s.25 6m-1d court clock!)",
        "key_statutes": [
            "HPSS (General Medical Services Contracts) Regs (NI) 2004 (S.R. 2004/140 Regs 15, 18, 20, 26 & Sch. 5 paras 15, 17, 19-21, 32-37, 107)",
            "Health and Social Care Act (NI) 2022 (2022 c. 3) & S.R. 2022 No. 109",
            "HPSS (Primary Medical Services Performers Lists) Regs (NI) 2004 (S.R. 2004/149) & S.R. 2010/222",
            "Public Services Ombudsman Act (NI) 2016 (2016 c. 4 ss.8, 15(2)(b), 16(2)(b), 21, 26, 52-53)",
            "UK GDPR Arts. 12(3), 15(1), 16, 19 & DPA 2018 Sch. 2 Pt. 3 para. 17",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Compartment A — UK GDPR SAR & Unredacted EHR Audit Trail",
                "action": "Serve pure Art. 15 SAR demanding full record + EMIS Web / Vision user-stamped VIEW_ATTACHMENT logs citing DPA 2018 Sch. 2 Pt. 3 para. 17; escalate delay to ICO s.165.",
                "forms_or_docs": ["UK GDPR Art. 15 SAR", "DPA 2018 s.165 ICO Complaint (if >1 mo)"],
                "statute_ref": "UK GDPR Arts. 12(3), 15(1) & DPA 2018 Sch. 2 Pt. 3 para. 17",
                "min_months": 0.5,
                "typical_months": 1.0,
                "max_months": 3.0,
                "gate_note": "Withhold DPA s.167 court threats until MCHP Stage 2 completes.",
            },
            {
                "step_no": 2,
                "phase": "Compartment B — MCHP Stage 1/2 (Lexical Firewall Checked)",
                "action": "Submit MCHP complaint verified with zero litigation tokens covering Reg. 15(6)/(8), Reg. 20, Sch. 5 paras 15/17/21(1)(b), and clinical triage failure.",
                "forms_or_docs": ["Compartment B MCHP Draft (Linted)", "Chronology Appendix"],
                "statute_ref": "1 Jan 2026 NIPSO HSC MCHP & S.R. 2004/140",
                "min_months": 0.25,
                "typical_months": 1.0,
                "max_months": 2.0,
                "gate_note": "HARD RULE: zero County Court / Civil Bill / damages / Vento tokens.",
            },
            {
                "step_no": 3,
                "phase": "SPPG Contract Para. 107 & Performers List RO Fork",
                "action": "Escalate to DoH SPPG (complaints.sppg@hscni.net) for Sch. 5 para. 107 Remedial/Breach Notice and route Probity Fork to SPPG RO or NIMDTA RO (if GP Registrar).",
                "forms_or_docs": ["SPPG Para. 107 Escalation", "EHR Probity Fork Report (Branch A/B)"],
                "statute_ref": "S.R. 2004/140 Sch. 5 para. 107 & S.R. 2010/222 Sch. 1 Pt. 1",
                "min_months": 1.0,
                "typical_months": 3.0,
                "max_months": 6.0,
                "gate_note": "Unilateral SPPG contract oversight does not require practice consent.",
            },
            {
                "step_no": 4,
                "phase": "NIPSO Clinical Professional Judgment Review (ss.15(2)(b)/16(2)(b))",
                "action": "Refer post-exhaustion report to NIPSO; note ss.52-53 standalone County Court relief post-report.",
                "forms_or_docs": ["Final MCHP Outcome Letter", "NIPSO Complaint Pack (Draft)"],
                "statute_ref": "Public Services Ombudsman Act (NI) 2016",
                "min_months": 4.0,
                "typical_months": 9.0,
                "max_months": 18.0,
                "gate_note": "Parallel DDA 1995 s.25 6m-1d deadline MUST be monitored independently.",
            },
        ],
    },
    "ni_dda_1995_part3_healthcare_county_court": {
        "track_id": "ni_dda_1995_part3_healthcare_county_court",
        "label": "NI County Court — DDA 1995 Part III Healthcare / Services & Ninth Addendum Vento",
        "jurisdiction": "NI",
        "track_kind": "civil",
        "forum": "Northern Ireland County Court (ECNI s.28 Conciliation -> s.25 Civil Bill)",
        "currency": "GBP",
        "monetary_jurisdiction": "Persuasive 6 Apr 2026 Vento bands: £1,300-£12,600 / £12,600-£37,700 / £37,700-£62,900+",
        "limitation_summary": "STRICT: (act_date + 6 months) - 1 day (DDA 1995 Sch. 3 Pt. II para. 6(1))",
        "key_statutes": [
            "Disability Discrimination Act 1995 (NI extent ss.19-21, 21B-21E, 25, 28, 55-58, Sch. 3)",
            "Disability Discrimination (NI) Order 2006 (S.I. 2006/312 (N.I. 1))",
            "County Courts (NI) Order 1980",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Offline Compartment C Preparation & Hard Limitation Lock",
                "action": "Compute exact `(act_date + 6 months) - 1 day` deadline; compile actual-notice or reasonable-adjustment evidence (ss.19-21, 58(1)-(3) agency liability).",
                "forms_or_docs": ["Limitation Watchdog Log", "Section 56 Statutory Questionnaire (Draft)"],
                "statute_ref": "DDA 1995 Sch. 3 Pt. II para. 6(1) & s.56",
                "min_months": 0.25,
                "typical_months": 1.0,
                "max_months": 2.0,
                "gate_note": "Keep strictly offline until MCHP Stage 2 completes or cliff approaches.",
            },
            {
                "step_no": 2,
                "phase": "ECNI Section 28 Conciliation",
                "action": "Engage Equality Commission for NI for advice and confidential s.28 conciliation (inadmissible without consent under s.28(7)).",
                "forms_or_docs": ["ECNI Assistance Request (Draft)"],
                "statute_ref": "DDA 1995 s.28",
                "min_months": 0.5,
                "typical_months": 1.5,
                "max_months": 3.0,
                "gate_note": "Verify whether conciliation pauses nothing — keep 6m-1d cliff.",
            },
            {
                "step_no": 3,
                "phase": "Issue NI County Court Civil Bill (Section 25)",
                "action": "File Civil Bill pleading ss.19-21, 55, 57, 58(1)-(3) and persuasive April 2026 Ninth Addendum Vento band.",
                "forms_or_docs": ["Civil Bill (Draft)", "Schedule of Injury to Feelings & Loss"],
                "statute_ref": "DDA 1995 s.25 & Sch. 3 para. 7",
                "min_months": 0.5,
                "typical_months": 1.5,
                "max_months": 3.0,
                "gate_note": "Human solicitor/LIP filing only; Equality Act 2010 strictly prohibited.",
            },
        ],
    },
    "ni_shared_tenancy_stalking_acoustic_harassment": {
        "track_id": "ni_shared_tenancy_stalking_acoustic_harassment",
        "label": "NI Shared Tenancy — Harassment, Stalking, Acoustic Speech & Talem Qualem Track",
        "jurisdiction": "NI",
        "track_kind": "civil",
        "forum": "Track A: NI County Court / High Court KBD / Ards & North Down BC · Track B: PSNI / PPS NI (sealed)",
        "currency": "GBP",
        "monetary_jurisdiction": "District Judge <= £20k; County Court <= £60k (2026 ref); High Court KBD unlimited",
        "limitation_summary": "3 yrs PI / Art. 7 DoK; 6 yrs contract/tenancy; 1 yr defamation (Limitation (NI) Order 1989)",
        "key_statutes": [
            "Protection from Harassment (NI) Order 1997 (Arts. 3-6)",
            "Protection from Stalking Act (NI) 2022",
            "Noise Act 1996 (34 dBA night rule) & Clean Neighbourhoods and Environment Act (NI) 2011",
            "Defamation Act (NI) 2022",
            "Offences Against the Person Act 1861 (ss.24, 42, 47 — Track B CRIMINAL_HOLD)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Dual-Track Segregation & Acoustic/Medical Baseline",
                "action": "Isolate criminal food-tampering / assault / s.5(3) false police report items into Track B CRIMINAL_HOLD; compile Southwark LBC v Mills & talem qualem reflex-epilepsy evidence.",
                "forms_or_docs": ["Track A Civil Schedule", "Track B Sealed Criminal Hold Index"],
                "statute_ref": "Protection from Harassment (NI) Order 1997 Art. 5",
                "min_months": 0.5,
                "typical_months": 1.5,
                "max_months": 3.0,
                "gate_note": "Castle Park Medical clinical records corroborate unilateral hearing & seizure vulnerability.",
            },
            {
                "step_no": 2,
                "phase": "Council / Housing Rights & LSANI Reg. 34 Assessment",
                "action": "File environmental/housing advocacy brief with Ards & North Down BC / Housing Rights NI and assess LSANI legal-aid eligibility.",
                "forms_or_docs": ["LSANI Reg. 34 Merits Summary", "Housing Advocacy Brief"],
                "statute_ref": "Clean Neighbourhoods and Environment Act (NI) 2011",
                "min_months": 1.0,
                "typical_months": 3.0,
                "max_months": 6.0,
                "gate_note": "No automated submission.",
            },
            {
                "step_no": 3,
                "phase": "Civil Injunction / Damages (County Court or KBD)",
                "action": "Seek Harassment Restraining Order / damages under Art. 5 using JSB NI Green Book (6th Ed.) psychiatric/neurological brackets.",
                "forms_or_docs": ["Writ / Civil Bill (Draft)", "Medical Causation Report"],
                "statute_ref": "Protection from Harassment (NI) Order 1997",
                "min_months": 3.0,
                "typical_months": 9.0,
                "max_months": 18.0,
                "gate_note": "Currency strictly locked to GBP.",
            },
        ],
    },
    "ni_cta_welfare_and_nihe_unblocking": {
        "track_id": "ni_cta_welfare_and_nihe_unblocking",
        "label": "NI Cross-Border CTA Welfare (UC50/LCWRA, PIP) & NIHE Homelessness Adjustment Track",
        "jurisdiction": "NI",
        "track_kind": "civil",
        "forum": "DfC NI (UC / PIP) & NIHE (Part II Homelessness + DDA 1995 s.21D)",
        "currency": "GBP",
        "monetary_jurisdiction": "Statutory benefit entitlement + backdated LCWRA revision/supersession",
        "limitation_summary": "Immediate filing advised; backdate via S.R. 2016/221 regs. 9, 24, 26",
        "key_statutes": [
            "Social Security (Medical Evidence) Regs (NI) 1976 (S.R. 1976/175 reg. 2(1)(b))",
            "Universal Credit Regs (NI) 2016 (S.R. 2016/216 regs 28, 40-41)",
            "Personal Independence Payment Regs (NI) 2016 (S.R. 2016/217 regs 8-10, 16)",
            "Decisions and Appeals Regs (NI) 2016 (S.R. 2016/221 regs 9, 24, 26)",
            "Social Security (Ireland) Order (NI) 2019 (S.R. 2019/77)",
            "Housing (NI) Order 1988 Part II (arts. 5, 6B, 7-11) & DDA 1995 s.21D(2)(b)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Trigger UC50 WCA Without NI GP Fit Note",
                "action": "Submit SEHSCT OOH/A&E records, RoI specialist/DSP reports, and GP registration obstruction log citing S.R. 1976/175 reg. 2(1)(b) & S.R. 2019/77 CTA Convention.",
                "forms_or_docs": ["UC50 Reg. 2(1)(b) Cover Packet", "BSO Registration Obstruction Evidence"],
                "statute_ref": "S.R. 1976/175 reg. 2(1)(b) & S.R. 2019/77",
                "min_months": 0.25,
                "typical_months": 0.75,
                "max_months": 2.0,
                "gate_note": "Never wait for an obstructed NI GP fit note before submitting.",
            },
            {
                "step_no": 2,
                "phase": "Initiate PIP & Serve NIHE Part II / DDA s.21D Adjustment Notice",
                "action": "File PIP claim directly (no fit note required) and serve written NIHE reasonable-adjustment notice barring unassisted single-day packing during transfers.",
                "forms_or_docs": ["PIP Initiation Packet", "NIHE DDA s.21D Reasonable-Adjustment Notice"],
                "statute_ref": "S.R. 2016/217 regs 8-10 & S.I. 1988/1990 arts. 5-11",
                "min_months": 0.25,
                "typical_months": 1.0,
                "max_months": 3.0,
                "gate_note": "DDA s.21D(2)(b) places justification onus on NIHE.",
            },
        ],
    },
    "roi_hse_clinical_negligence_high_court": {
        "track_id": "roi_hse_clinical_negligence_high_court",
        "label": "ROI HSE Clinical / Psychiatric Negligence — High Court (PIAB s.3(d) EXEMPT)",
        "jurisdiction": "ROI",
        "track_kind": "civil",
        "forum": "ROI High Court (Personal Injuries List) · State Claims Agency (CIS) · Medical Council / MHC",
        "currency": "EUR",
        "monetary_jurisdiction": "High Court unlimited (EUR); Judicial Council PI Guidelines reference",
        "limitation_summary": "STRICT 2 YRS PI / DoK (1991 Act ss.2-3); PIAB Act 2003 s.3(d) EXEMPT — PIAB does NOT stop clock!",
        "key_statutes": [
            "PIAB Act 2003, s. 3(d) (Clinical Negligence Statutory Exemption)",
            "Statute of Limitations (Amendment) Act 1991, ss. 2-3 & 1957 Act s. 48",
            "Civil Liability and Courts Act 2004 (ss. 8, 14)",
            "Dunne v National Maternity Hospital [1989] IR 91 & Cooke v Cronin [1999] IESC 54",
            "Assisted Decision-Making (Capacity) Act 2015 (Standing separation for sibling/family track)",
            "GDPR Arts. 15/16 & FOI Act 2014 s. 9",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Standing Split & Full Medical Records / FOI s.9",
                "action": "Separate Sub-Track 1A (CLAIMANT_DIRECT) from Sub-Track 1B (FAMILY_SIBLING_ADM_2015); request complete HSE/Claddagh/psychiatric records and preserve exact dates.",
                "forms_or_docs": ["GDPR Art. 15 SAR", "FOI Act 2014 s.9 Rectification Request"],
                "statute_ref": "GDPR Art. 15/16 & ADM (Capacity) Act 2015",
                "min_months": 1.0,
                "typical_months": 2.0,
                "max_months": 4.0,
                "gate_note": "Never conflate direct claimant standing with sibling/family plaintiff standing.",
            },
            {
                "step_no": 2,
                "phase": "Independent Expert Medical Report (Cooke v Cronin Gate)",
                "action": "Instruct independent consultant to assess Dunne [1989] breach of duty and causation BEFORE issuing any clinical negligence Summons.",
                "forms_or_docs": ["Independent Expert Liability & Causation Report"],
                "statute_ref": "Cooke v Cronin [1999] IESC 54",
                "min_months": 2.0,
                "typical_months": 5.0,
                "max_months": 9.0,
                "gate_note": "PIAB Form A does NOT pause the 2-year clock for clinical negligence.",
            },
            {
                "step_no": 3,
                "phase": "s.8 Letter of Claim & High Court PI Summons",
                "action": "Serve s.8 letter and issue High Court Personal Injuries Summons with s.14 verifying affidavit.",
                "forms_or_docs": ["s.8 Letter of Claim", "PI Summons", "s.14 Affidavit"],
                "statute_ref": "Civil Liability and Courts Act 2004 ss. 8, 14",
                "min_months": 1.0,
                "typical_months": 2.5,
                "max_months": 5.0,
                "gate_note": "Solicitor drafting & filing required; automated_submission_allowed = False.",
            },
        ],
    },
    "ni_higher_education_sendo_pid_nipso": {
        "track_id": "ni_higher_education_sendo_pid_nipso",
        "label": "NI Higher Education (QUB) — SENDO 2005, DDA 1995, PID Whistleblower & NIPSO",
        "jurisdiction": "NI",
        "track_kind": "civil",
        "forum": "NI County Court (SENDO/DDA) · OITFET (PID) · NIPSO",
        "currency": "GBP",
        "monetary_jurisdiction": "County Court / OITFET statutory compensation; NIPSO non-binding redress",
        "limitation_summary": "STRICT 6 mo SENDO/DDA County Court (+2 mo ECNI conciliation); NIPSO does NOT stay court clocks!",
        "key_statutes": [
            "Special Educational Needs and Disability (NI) Order 2005 (SENDO)",
            "Disability Discrimination Act 1995 (NI as amended)",
            "Public Interest Disclosure (NI) Order 1998",
            "Public Services Ombudsman Act (NI) 2016",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "DPA 2018 SAR & Whistleblower Statement Contradiction Audit",
                "action": "Audit QUB whistleblower intake/refusal records, RVH/BCH correspondence, and student accommodation eviction chronology.",
                "forms_or_docs": ["DPA 2018 Art. 15 SAR", "Contradiction Matrix"],
                "statute_ref": "DPA 2018 / PID (NI) Order 1998",
                "min_months": 0.5,
                "typical_months": 1.5,
                "max_months": 3.0,
                "gate_note": "Never cite GB Equality Act 2010 on QUB NI claims.",
            },
            {
                "step_no": 2,
                "phase": "ECNI Conciliation & Parallel County Court / NIPSO Review",
                "action": "File SENDO/DDA Part III protective claim before 6-month cliff while maintaining NIPSO maladministration review separately.",
                "forms_or_docs": ["ECNI Assistance Request", "County Court Civil Bill (Draft)"],
                "statute_ref": "SENDO 2005 & Public Services Ombudsman Act (NI) 2016",
                "min_months": 1.0,
                "typical_months": 4.0,
                "max_months": 12.0,
                "gate_note": "NIPSO does NOT stop limitation clocks for private landlord or civil claims.",
            },
        ],
    },
    "roi_higher_education_equal_status_ombudsman_jr": {
        "track_id": "roi_higher_education_equal_status_ombudsman_jr",
        "label": "ROI Higher Education (NUIG / UoG) — Equal Status WRC, Ombudsman & Order 84 JR",
        "jurisdiction": "ROI",
        "track_kind": "civil",
        "forum": "WRC (Equal Status) · Office of the Ombudsman (IE) · ROI High Court Order 84 JR",
        "currency": "EUR",
        "monetary_jurisdiction": "Equal Status up to €15,000; Order 84 JR certiorari quashing invalid suspension",
        "limitation_summary": "STRICT: 2 mo ES.1 notice; 3 mo Order 84 JR; 6 mo WRC; 2 yr PI; 6 yr contract",
        "key_statutes": [
            "Equal Status Acts 2000-2018 (ss. 4, 7, 21)",
            "Disability Act 2005 & Universities Act 1997",
            "NUIG QA611 & Ombudsman (Amendment) Act 2012",
            "Rules of the Superior Courts Order 84 (Judicial Review)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "LENS Accommodation Crosswalk & GDPR/FOI Completeness",
                "action": "Reconcile longitudinal 2017-2024 LENS Needs Assessments against QA611 / PSA INT:2025:0305 / invalid suspension / MGO refusal.",
                "forms_or_docs": ["LENS Accommodation Table", "GDPR Art. 15 / FOI 2014 Pack"],
                "statute_ref": "Equal Status Acts 2000-2018 & QA611",
                "min_months": 0.5,
                "typical_months": 1.0,
                "max_months": 2.0,
                "gate_note": "Verify Form ES.1 2-month statutory notification deadline immediately.",
            },
            {
                "step_no": 2,
                "phase": "WRC Equal Status / Ombudsman / Order 84 JR Triage",
                "action": "Assess WRC referral (6 mo), Ombudsman determination review, and 3-month High Court Order 84 JR for any unlawful suspension/withdrawal decision.",
                "forms_or_docs": ["Form ES.1 / WRC Draft", "Order 84 Statement of Grounds (Draft)"],
                "statute_ref": "RSC Order 84 & WRC Act 2015 s. 41",
                "min_months": 1.0,
                "typical_months": 6.0,
                "max_months": 16.0,
                "gate_note": "Currency strictly locked to EUR.",
            },
        ],
    },
    "ni_nihe_licensee_homelessness_dda_jr": {
        "track_id": "ni_nihe_licensee_homelessness_dda_jr",
        "label": "NIHE Homelessness & HMO Licensee Review — Art. 11A/11B, DDA 1995 s.21D & Order 53 JR",
        "jurisdiction": "NI",
        "track_kind": "civil",
        "forum": "NIHE Internal Review (Art. 11A) -> NI County Court Appeal (Art. 11B) / Order 53 JR",
        "currency": "GBP",
        "monetary_jurisdiction": "Statutory housing duty, interim accommodation & DDA 1995 s. 25 County Court relief",
        "limitation_summary": "STRICT 21 days Art. 11A internal review; 21 days Art. 11B County Court appeal; 3 mo Order 53 JR",
        "key_statutes": [
            "Housing (NI) Order 1988 Part II (Arts. 5, 6B, 7-11, 11A, 11B)",
            "Disability Discrimination Act 1995 (NI) ss. 19-21, 21B-21E (s. 21D(2)(b) onus on NIHE)",
            "Noise Act 1996 (34 dBA night rule) & Clean Neighbourhoods and Environment Act (NI) 2011",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Art. 11A 21-Day Review, Acoustic Defense & IG Archiving Guard",
                "action": "Submit 55-60 dBA speech-to-text auxiliary-aid defense, note Environmental Health sole statutory noise-offence role, and archive any HMO incident recordings privately off public feeds (nihe.pdf p. 7).",
                "forms_or_docs": ["Art. 11A Review Request (Draft)", "DDA s. 21D Adjustment Notice"],
                "statute_ref": "Housing (NI) Order 1988 Art. 11A & DDA 1995 s. 21D",
                "min_months": 0.25,
                "typical_months": 0.75,
                "max_months": 1.5,
                "gate_note": "Strictly track the 21-day Art. 11A/11B statutory windows.",
            },
            {
                "step_no": 2,
                "phase": "Art. 11B NI County Court Appeal / Order 53 JR",
                "action": "Appeal adverse Art. 11A decision on point of law within 21 days to NI County Court (or Order 53 JR within 3 mo).",
                "forms_or_docs": ["Art. 11B Notice of Appeal (Draft)", "Exhibit Bundle"],
                "statute_ref": "Housing (NI) Order 1988 Art. 11B",
                "min_months": 1.0,
                "typical_months": 3.0,
                "max_months": 6.0,
                "gate_note": "Human solicitor review & filing required.",
            },
        ],
    },
    "cross_border_galway_london_belfast_harassment_and_contract": {
        "track_id": "cross_border_galway_london_belfast_harassment_and_contract",
        "label": "Cross-Border Galway / London / Belfast — Threat Hold (Met/Garda), Harassment & Shared-Work Contract",
        "jurisdiction": "CROSS_BORDER_NI_ROI",
        "track_kind": "dual_track",
        "forum": "Track B: Met Police / Garda / PSNI (sealed) · Track A1/A2: E&W High/County Court or ROI High Court",
        "currency": "GBP",
        "monetary_jurisdiction": "Forum-dependent (GBP in E&W; EUR in ROI). WFO requires verified asset/dissipation proof & cross-undertaking risk!",
        "limitation_summary": "E&W: 6 yr PHA 1997 s.27AB harassment / 6 yr contract / 3 yr PI · ROI: 2 yr PI / 6 yr contract",
        "key_statutes": [
            "Track B (E&W): Offences Against the Person Act 1861 s. 16 & Protection from Harassment Act 1997 s. 4",
            "Track B (ROI): Non-Fatal Offences Against the Person Act 1997 ss. 5, 10",
            "Track A1 (E&W): Protection from Harassment Act 1997 s. 3 (6-yr limit under Limitation Act 1980 s. 27AB)",
            "Track A2: Limitation Act 1980 s. 5 (E&W) / Statute of Limitations 1957 s. 11 (ROI) — 6-yr contract / quantum meruit",
            "Hague Judgments Convention 2019 (post-July 2025 UK <-> EU/Ireland civil judgment recognition)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Track B (CRIMINAL_HOLD) — Remote Belfast -> Met Police / Garda Custody Pack",
                "action": "Preserve unaltered WhatsApp/Telegram/.opus threat exhibits with SHA-256 manifest tied to existing Met Crime Reference; request remote victim update via Met / PSNI liaison. Maintain ZERO direct contact.",
                "forms_or_docs": ["Sealed Track B Custody Index", "Remote Victim Update Summary"],
                "statute_ref": "OAPA 1861 s. 16 / Victims' Code (E&W) / NFOAPA 1997 (ROI)",
                "min_months": 0.25,
                "typical_months": 1.0,
                "max_months": 3.0,
                "gate_note": "NEVER mix CRIMINAL_HOLD threat records into civil Part I or contact respondent directly.",
            },
            {
                "step_no": 2,
                "phase": "Track A1 & A2 Forum Triage (Galway vs London) & Shared-Work Matrix",
                "action": "Instruct cross-border counsel to select territorial forum (E&W for London acts vs ROI for Galway acts) and audit the 358-file verbal-contract / shared-work / dilution chronology.",
                "forms_or_docs": ["Forum & Limitation Memo", "Shared-Work Exhibit Schedule"],
                "statute_ref": "PHA 1997 s. 3 / Limitation Act 1980 ss. 5, 27AB / Hague 2019",
                "min_months": 1.0,
                "typical_months": 3.0,
                "max_months": 6.0,
                "gate_note": "CAUTION: Worldwide Freezing Orders require strict asset/dissipation proof and carry heavy cross-undertaking cost risk.",
            },
        ],
    },
    "roi_domestic_abuse_safety_orders": {
        "track_id": "roi_domestic_abuse_safety_orders",
        "label": "ROI Domestic / Family Abuse Safety, Protection & Barring Order Track",
        "jurisdiction": "ROI",
        "track_kind": "criminal",
        "forum": "District Court (Family Law) / An Garda Síochána (safety-hold track)",
        "currency": "EUR",
        "monetary_jurisdiction": "Protective orders & criminal referral (separate from civil damages)",
        "limitation_summary": "Urgent ex-parte / interim orders available; criminal coercive control & threat offences preserved under CRIMINAL_HOLD",
        "key_statutes": [
            "Domestic Violence Act 2018 (Safety, Protection, Barring Orders & s.39 coercive control)",
            "Non-Fatal Offences Against the Person Act 1997 (harassment / threats)",
            "Residential Tenancies Acts 2004-2024 (separate RTB occupancy pathway)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Safety-Hold Quarantine & Custody Preservation",
                "action": "Quarantine abuse/threat messages, screenshots, and audio under CRIMINAL_HOLD + safety_hold=True with SHA-256 chain of custody.",
                "forms_or_docs": ["Sealed Incident Log", "SHA-256 Media Manifest"],
                "statute_ref": "Domestic Violence Act 2018",
                "min_months": 0.1,
                "typical_months": 0.25,
                "max_months": 0.5,
                "gate_note": "Hard-excluded from routine civil disclosure bundles.",
            },
            {
                "step_no": 2,
                "phase": "Legal Aid / Solicitor Urgent Protection Review",
                "action": "Consult Legal Aid Board / family-law solicitor regarding Safety Order, Protection Order, or Barring Order application at District Court.",
                "forms_or_docs": ["Draft Affidavit / Chronology", "Support Records"],
                "statute_ref": "Domestic Violence Act 2018 ss.6-10",
                "min_months": 0.1,
                "typical_months": 0.5,
                "max_months": 1.5,
                "gate_note": "Manual human review & filing only (automated_submission_allowed = False).",
            },
            {
                "step_no": 3,
                "phase": "Parallel Garda Criminal Preservation (Optional / Solicitor-Led)",
                "action": "Where criminal threats or coercive control (s.39) are evidenced, provide one-way sealed pack to Gardaí upon legal advice.",
                "forms_or_docs": ["One-Way Sealed Referral Pack"],
                "statute_ref": "Domestic Violence Act 2018 s.39 / NFOAPA 1997",
                "min_months": 1.0,
                "typical_months": 6.0,
                "max_months": 18.0,
                "gate_note": "Never auto-submit.",
            },
        ],
    },
    "cross_border_crypto_threat_preservation": {
        "track_id": "cross_border_crypto_threat_preservation",
        "label": "Cross-Border NI/ROI Cryptocurrency & Threat-to-Life Preservation Track",
        "jurisdiction": "NI",
        "track_kind": "criminal",
        "forum": "PSNI / PPS NI & An Garda Síochána / GNECB (One-Way Sealed Track B)",
        "currency": "GBP",
        "monetary_jurisdiction": "Criminal investigation / POCA preservation (separate from civil claim)",
        "limitation_summary": "No general time limit for indictable offences; preserve blockchain TXIDs/wallet hashes & threat originals immediately",
        "key_statutes": [
            "Protection from Harassment (NI) Order 1997",
            "Offences Against the Person Act 1861 (threats to kill)",
            "Non-Fatal Offences Against the Person Act 1997 (ROI)",
            "Proceeds of Crime Act 2002 / Criminal Justice (Money Laundering & Terrorist Financing)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Offline Crypto IOC Extraction & Custody Sealing",
                "action": "Extract BTC/ETH/TXID/exchange IOCs strictly offline into CRIMINAL_HOLD ledger with zero external blockchain API calls.",
                "forms_or_docs": ["Offline IOC Preservation Ledger", "SHA-256 Email/DM Originals"],
                "statute_ref": "PACE (NI) Order 1989 / Evidence handling",
                "min_months": 0.1,
                "typical_months": 0.25,
                "max_months": 0.5,
                "gate_note": "Zero external egress; zero civil Order 24 bleed.",
            },
            {
                "step_no": 2,
                "phase": "Solicitor Cross-Border Risk Assessment (NI ↔ ROI)",
                "action": "Review jurisdictional nexus (PSNI vs Garda GNECB) and witness safety protections prior to voluntary disclosure.",
                "forms_or_docs": ["Redacted Executive Summary", "Cross-Border Referral Index"],
                "statute_ref": "Criminal Justice (NI) Order 2008 / Justice (NI) Act 2002",
                "min_months": 0.25,
                "typical_months": 1.0,
                "max_months": 2.0,
                "gate_note": "Human solicitor review mandatory.",
            },
            {
                "step_no": 3,
                "phase": "Law-Enforcement Preservation & Investigation",
                "action": "Law enforcement conducts formal exchange requests/preservation orders (never conducted by claimant tools).",
                "forms_or_docs": ["Crime Reference Receipt"],
                "statute_ref": "Proceeds of Crime Act 2002",
                "min_months": 3.0,
                "typical_months": 12.0,
                "max_months": 24.0,
                "gate_note": "Strict zero auto-submission.",
            },
        ],
    },
    "ni_oitfet": {
        "track_id": "ni_oitfet",
        "label": "NI OITFET — Industrial & Fair Employment Tribunals (Employment DDA 1995)",
        "jurisdiction": "NI",
        "track_kind": "civil",
        "forum": "Office of the Industrial Tribunals & Fair Employment Tribunal (OITFET), Belfast",
        "currency": "GBP",
        "monetary_jurisdiction": "Uncapped for DDA 1995 disability discrimination (compensatory + injury to feelings)",
        "limitation_summary": "STRICT 3 MONTHS less 1 day (+ LRA Early Conciliation mandatory stop-clock)",
        "key_statutes": [
            "Disability Discrimination Act 1995 (NI) Part II (incl. ss.57-58 personal liability)",
            "Industrial Tribunals (NI) Order 1996",
            "Employment Act (NI) 2016 (LRA Early Conciliation)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "LRA Early Conciliation (Mandatory)",
                "action": "Notify Labour Relations Agency (LRA) NI BEFORE expiry of the 3-month primary deadline to receive Early Conciliation Certificate.",
                "forms_or_docs": ["LRA EC Notification", "Early Conciliation Certificate"],
                "statute_ref": "Employment Act (NI) 2016",
                "min_months": 0.25,
                "typical_months": 1.0,
                "max_months": 1.5,
                "gate_note": "CRITICAL: 3-month deadline is strictly enforced.",
            },
            {
                "step_no": 2,
                "phase": "Submit ET1 Claim Form & Schedule",
                "action": "Lodge ET1 pleading DDA 1995 (NI) claims (never GB Equality Act 2010), comparator/adjustment failures, and personal respondent if ss.57-58 applies.",
                "forms_or_docs": ["ET1 Claim Form", "Particulars of Claim", "LRA EC Certificate Number"],
                "statute_ref": "OITFET Rules of Procedure",
                "min_months": 0.25,
                "typical_months": 0.5,
                "max_months": 1.0,
                "gate_note": "Manual review & submission by claimant/representative.",
            },
            {
                "step_no": 3,
                "phase": "ET3 Response, CMP & Discovery",
                "action": "Employer files ET3 within 28 days; Case Management Preliminary Hearing sets timetable, medical proof, and bundle exchange.",
                "forms_or_docs": ["ET3 Response", "Case Management Agenda", "Agreed Hearing Bundle"],
                "statute_ref": "Industrial Tribunals Rules (NI)",
                "min_months": 3.0,
                "typical_months": 6.0,
                "max_months": 10.0,
                "gate_note": "Prepare disability impact statement & GP records.",
            },
            {
                "step_no": 4,
                "phase": "Full Merits & Remedy Hearing",
                "action": "Tribunal hears evidence, issues liability & remedy decision (injury to feelings Vento bands + financial loss + interest).",
                "forms_or_docs": ["Witness Statements", "Updated Schedule of Loss"],
                "statute_ref": "DDA 1995 (NI) s.17A",
                "min_months": 2.0,
                "typical_months": 5.0,
                "max_months": 9.0,
                "gate_note": "Listing times vary with OITFET backlog.",
            },
        ],
    },
    "ni_nipso": {
        "track_id": "ni_nipso",
        "label": "NIPSO — NI Public Services Ombudsman (Maladministration)",
        "jurisdiction": "NI",
        "track_kind": "civil",
        "forum": "Northern Ireland Public Services Ombudsman (Belfast)",
        "currency": "GBP",
        "monetary_jurisdiction": "Non-binding/recommended redress, apologies & systemic reform",
        "limitation_summary": "Generally 6 months from exhausting internal complaints procedure",
        "key_statutes": ["Public Services Ombudsman Act (NI) 2016"],
        "steps": [
            {
                "step_no": 1,
                "phase": "Exhaust Internal Complaints Procedure",
                "action": "Complete final stage of listed public body (e.g., university / HSC Trust) internal complaints procedure and retain final outcome letter.",
                "forms_or_docs": ["Final Internal Outcome Letter", "Complaint Chronology"],
                "statute_ref": "Public Services Ombudsman Act (NI) 2016 s.26",
                "min_months": 1.0,
                "typical_months": 3.0,
                "max_months": 6.0,
                "gate_note": "NIPSO usually requires internal exhaustion first.",
            },
            {
                "step_no": 2,
                "phase": "Submit Draft NIPSO Complaint Pack",
                "action": "Compile factual maladministration chronology, evidence schedule, and claimed injustice.",
                "forms_or_docs": ["NIPSO Complaint Form (Draft)", "Exhibit Schedule"],
                "statute_ref": "Public Services Ombudsman Act (NI) 2016",
                "min_months": 1.0,
                "typical_months": 3.0,
                "max_months": 6.0,
                "gate_note": "Assessment & admissibility decision.",
            },
            {
                "step_no": 3,
                "phase": "Investigation & Final Report",
                "action": "NIPSO investigates records, shares provisional findings for comment, publishes report.",
                "forms_or_docs": ["Comment on Draft Report"],
                "statute_ref": "Public Services Ombudsman Act (NI) 2016",
                "min_months": 4.0,
                "typical_months": 9.0,
                "max_months": 18.0,
                "gate_note": "Parallel civil damages claims are NOT stopped by NIPSO.",
            },
        ],
    },
    "roi_piab_high_court": {
        "track_id": "roi_piab_high_court",
        "label": "ROI PIAB / Injuries Resolution Board → High/Circuit Court",
        "jurisdiction": "ROI",
        "track_kind": "civil",
        "forum": "Injuries Resolution Board (PIAB) → ROI Circuit / High Court",
        "currency": "EUR",
        "monetary_jurisdiction": "Circuit Court up to €75,000 (€60,000 PI); High Court unlimited",
        "limitation_summary": "STRICT 2 YRS PI (Statute of Limitations 1991 s.3); s.8 Letter 1 mo; PIAB s.50 stop-clock",
        "key_statutes": [
            "Statute of Limitations (Amendment) Act 1991 s.3 (2-yr PI limit)",
            "Personal Injuries Assessment Board Acts 2003-2022 (s.50 stop-clock)",
            "Civil Liability and Courts Act 2004 (ss.7, 8, 14)",
            "Judicial Council Personal Injuries Guidelines",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "s.8 Letter of Claim & Medical Report (Form A Prep)",
                "action": "Serve s.8 Letter of Claim within 1 month of alleged wrong (where possible) and obtain treating doctor medical report.",
                "forms_or_docs": ["s.8 Letter of Claim", "Medical Report", "Special Damages Receipts"],
                "statute_ref": "Civil Liability and Courts Act 2004 s.8",
                "min_months": 0.5,
                "typical_months": 2.0,
                "max_months": 4.0,
                "gate_note": "CRITICAL: 2-year ROI limitation is 1 year shorter than NI.",
            },
            {
                "step_no": 2,
                "phase": "PIAB / IRB Application (Stops Clock under s.50)",
                "action": "Submit completed Form A + medical report + fee (if non-exempt PI claim). s.50 stops limitation clock until 6 mo post-authorisation.",
                "forms_or_docs": ["PIAB Form A (Draft)", "Medical Report", "Proof of Submission"],
                "statute_ref": "PIAB Acts 2003-2022 s.50",
                "min_months": 0.5,
                "typical_months": 1.0,
                "max_months": 2.0,
                "gate_note": "Note: certain harassment/psychiatric/assault claims may receive early authorisation.",
            },
            {
                "step_no": 3,
                "phase": "PIAB Assessment / Mediation / Authorisation",
                "action": "Respondent consents/declines assessment (90 days); if assessed or declined, Board issues award or Authorisation to sue.",
                "forms_or_docs": ["PIAB Authorisation", "Independent Medical Exam"],
                "statute_ref": "PIAB Acts 2003-2022",
                "min_months": 3.0,
                "typical_months": 9.0,
                "max_months": 15.0,
                "gate_note": "6 months left from Authorisation date (plus pre-application balance).",
            },
            {
                "step_no": 4,
                "phase": "Issue Personal Injuries Summons + s.14 Affidavit",
                "action": "File Personal Injuries Summons in Circuit/High Court with verifying s.14 affidavit and serve defendant.",
                "forms_or_docs": ["PI Summons", "s.14 Verifying Affidavit", "PIAB Authorisation"],
                "statute_ref": "Civil Liability and Courts Act 2004 s.14",
                "min_months": 1.0,
                "typical_months": 2.5,
                "max_months": 6.0,
                "gate_note": "Solicitor drafting & filing required.",
            },
            {
                "step_no": 5,
                "phase": "Defence, Discovery, Mediation & Trial",
                "action": "Exchange Defence, Discovery (RSC Order 31), expert reports, mandatory mediation consideration, and trial/settlement.",
                "forms_or_docs": ["Affidavit of Discovery", "Book of Pleadings", "Schedule of Special Damages"],
                "statute_ref": "Rules of the Superior Courts / Mediation Act 2017",
                "min_months": 9.0,
                "typical_months": 18.0,
                "max_months": 36.0,
                "gate_note": "Hague 2019 / cross-border enforcement review if defendant holds assets in NI.",
            },
        ],
    },
    "roi_wrc_equal_status": {
        "track_id": "roi_wrc_equal_status",
        "label": "ROI WRC / Equal Status Acts (Reasonable Accommodation / Employment)",
        "jurisdiction": "ROI",
        "track_kind": "civil",
        "forum": "Workplace Relations Commission (WRC)",
        "currency": "EUR",
        "monetary_jurisdiction": "Equal Status up to €15,000; Employment Equality up to 2 yrs pay / €40,000",
        "limitation_summary": "STRICT: ES.1 notice within 2 mo (Equal Status); WRC complaint within 6 mo (extendable to 12 mo)",
        "key_statutes": [
            "Equal Status Acts 2000-2018 (ss.2, 4, 21)",
            "Employment Equality Acts 1998-2021",
            "Workplace Relations Act 2015",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Form ES.1 Statutory Notification (Equal Status Only)",
                "action": "Serve written ES.1 notice within 2 months of prohibited conduct (may extend to 4 mo on reasonable cause).",
                "forms_or_docs": ["Form ES.1 (Draft)", "Proof of Delivery"],
                "statute_ref": "Equal Status Act 2000 s.21",
                "min_months": 0.25,
                "typical_months": 1.0,
                "max_months": 2.0,
                "gate_note": "Mandatory pre-step for Equal Status claims.",
            },
            {
                "step_no": 2,
                "phase": "Lodge WRC Complaint Form",
                "action": "Submit draft complaint within 6 months of most recent discriminatory act.",
                "forms_or_docs": ["WRC Complaint Form (Draft)", "Chronology Appendix"],
                "statute_ref": "Workplace Relations Act 2015 s.41",
                "min_months": 0.25,
                "typical_months": 0.5,
                "max_months": 1.0,
                "gate_note": "Verify exact 6-mo deadline with solicitor.",
            },
            {
                "step_no": 3,
                "phase": "WRC Mediation / Written Submissions & Hearing",
                "action": "Optional mediation, exchange written submissions & exhibits, attend Adjudication Officer hearing.",
                "forms_or_docs": ["Written Legal Submission", "Exhibit Bundle"],
                "statute_ref": "Workplace Relations Act 2015",
                "min_months": 4.0,
                "typical_months": 9.0,
                "max_months": 16.0,
                "gate_note": "Labour Court / Circuit Court appeal window strictly timed.",
            },
        ],
    },
    "uk_eng_civil_et": {
        "track_id": "uk_eng_civil_et",
        "label": "UK (England & Wales) Civil Court / Employment Tribunal",
        "jurisdiction": "UK-ENG",
        "track_kind": "civil",
        "forum": "County Court / High Court (King's Bench) / Employment Tribunal (E&W)",
        "currency": "GBP",
        "monetary_jurisdiction": "Track-based civil / uncapped Equality Act 2010 ET",
        "limitation_summary": "3 yrs PI / 6 yrs contract-tort / 3 mo ET (+ ACAS EC) — England & Wales ONLY",
        "key_statutes": [
            "Equality Act 2010 (UK-ENG ONLY — NOT Northern Ireland)",
            "Limitation Act 1980",
            "Civil Procedure Rules (CPR Parts 7, 16, 31)",
            "UK GDPR / Data Protection Act 2018",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Pre-Action Protocol / ACAS Early Conciliation",
                "action": "Serve CPR Letter Before Claim (or ACAS EC notice for ET claims) and assemble statutory timeline.",
                "forms_or_docs": ["Letter Before Claim", "ACAS EC Certificate (if ET)"],
                "statute_ref": "CPR Pre-Action PD / Employment Tribunals Act 1996",
                "min_months": 0.5,
                "typical_months": 1.5,
                "max_months": 3.0,
                "gate_note": "Applies to UK-ENG cases only; never cite Equality Act 2010 in NI.",
            },
            {
                "step_no": 2,
                "phase": "Issue Claim Form (N1 / ET1) & Particulars",
                "action": "File N1 (County/High Court) or ET1 with supporting chronology and schedule of loss.",
                "forms_or_docs": ["Form N1 / ET1", "Particulars of Claim", "Schedule of Loss"],
                "statute_ref": "CPR Part 7 & Part 16",
                "min_months": 0.5,
                "typical_months": 1.5,
                "max_months": 3.0,
                "gate_note": "Human review & filing only.",
            },
            {
                "step_no": 3,
                "phase": "Allocation, Disclosure & Hearing",
                "action": "Exchange Defence, CPR Part 31 disclosure, witness statements, trial/remedy hearing.",
                "forms_or_docs": ["Directions Questionnaire", "Disclosure List N265", "Trial Bundle"],
                "statute_ref": "CPR Part 31",
                "min_months": 6.0,
                "typical_months": 12.0,
                "max_months": 24.0,
                "gate_note": "Listing duration varies by regional track allocation.",
            },
        ],
    },
    "criminal_psni_pps_ni": {
        "track_id": "criminal_psni_pps_ni",
        "label": "NI Criminal Referral (One-Way Sealed) — PSNI / PPS NI",
        "jurisdiction": "NI",
        "track_kind": "criminal",
        "forum": "Police Service of Northern Ireland (PSNI) → Public Prosecution Service (PPS NI)",
        "currency": "GBP",
        "monetary_jurisdiction": "Public prosecution (court may consider compensation/confiscation orders)",
        "limitation_summary": "No general time limit for indictable offences; 6 mo summary-only (Magistrates' Courts (NI) Order 1981)",
        "key_statutes": [
            "Protection from Harassment (NI) Order 1997 (Arts. 4, 5(6), 6)",
            "Fraud Act 2006 / Theft Act (NI) 1969",
            "Criminal Justice (NI) Order 2008 / Proceeds of Crime Act 2002",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "Strict Isolation & Implied-Undertaking Screen",
                "action": "Generate one-way sealed pack containing ONLY CRIMINAL_HOLD / SHARED_FACT raw originals + SHA-256 chain-of-custody manifest. EXCLUDE all OPPONENT_DISCOVERY and civil LPP/litigation strategy.",
                "forms_or_docs": ["Sealed Criminal Referral Manifest", "SHA-256 Custody Ledger Extract"],
                "statute_ref": "RCJ (NI) 1980 Order 24 implied undertaking firewall",
                "min_months": 0.25,
                "typical_months": 0.5,
                "max_months": 1.0,
                "gate_note": "Hard safety screen: protect witness safety & prevent civil contamination.",
            },
            {
                "step_no": 2,
                "phase": "Solicitor Safety Review & Witness Statement Prep",
                "action": "Review risks with criminal/litigation solicitor before voluntary report; preserve original devices/media read-only.",
                "forms_or_docs": ["Factual Incident Chronology (Redacted)", "Media Hash Sheet"],
                "statute_ref": "PACE (NI) Order 1989 / Evidence handling",
                "min_months": 0.5,
                "typical_months": 1.0,
                "max_months": 2.0,
                "gate_note": "No automated submission to PSNI/PPS.",
            },
            {
                "step_no": 3,
                "phase": "PSNI Investigation & PPS NI Charging File",
                "action": "Police assess offences, collect independent corroboration/forensics, submit file to PPS NI for Test for Prosecution decision.",
                "forms_or_docs": ["Crime Reference Number", "Evidential Submission Receipt"],
                "statute_ref": "Justice (NI) Act 2002 (PPS Code for Prosecutors)",
                "min_months": 3.0,
                "typical_months": 9.0,
                "max_months": 24.0,
                "gate_note": "Prosecution decision rests solely with PSNI / PPS NI.",
            },
            {
                "step_no": 4,
                "phase": "Magistrates' / Crown Court Trial & Sentencing",
                "action": "Summons/committal, Crown Court arraignment, trial, verdict, sentencing & ancillary orders.",
                "forms_or_docs": ["Victim Impact Statement (if invited)"],
                "statute_ref": "Criminal Justice (NI) Order 2008",
                "min_months": 6.0,
                "typical_months": 15.0,
                "max_months": 36.0,
                "gate_note": "Parallel civil proceedings may be stayed if criminal trial prejudice arises.",
            },
        ],
    },
    "criminal_garda_dpp_roi": {
        "track_id": "criminal_garda_dpp_roi",
        "label": "ROI Criminal Referral (One-Way Sealed) — An Garda Síochána / DPP",
        "jurisdiction": "ROI",
        "track_kind": "criminal",
        "forum": "An Garda Síochána → Office of the Director of Public Prosecutions (DPP)",
        "currency": "EUR",
        "monetary_jurisdiction": "Public prosecution (potential s.6 Criminal Justice Act 1993 compensation order)",
        "limitation_summary": "No general limit for indictable offences; 6 mo summary-only (Petty Sessions Act 1851 s.10(4))",
        "key_statutes": [
            "Non-Fatal Offences Against the Person Act 1997 (as amended, s.10 Harassment/Stalking)",
            "Criminal Justice (Theft and Fraud Offences) Act 2001",
            "Criminal Justice (Offences Relating to Information Systems) Act 2017",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "One-Way Sealed Pack & Privilege Exclusion",
                "action": "Export isolated CRIMINAL_HOLD / SHARED_FACT originals with SHA-256 chain-of-custody ledger. Hard-exclude civil strategy and opponent discovery.",
                "forms_or_docs": ["Sealed Garda Referral Manifest", "SHA-256 Custody Extract"],
                "statute_ref": "RSC Order 31 implied undertaking",
                "min_months": 0.25,
                "typical_months": 0.5,
                "max_months": 1.0,
                "gate_note": "Verify safety precautions with solicitor first.",
            },
            {
                "step_no": 2,
                "phase": "Garda Investigation & DPP File",
                "action": "Voluntary statement to Gardaí; Garda investigation builds file for DPP direction on summary vs. indictable trial.",
                "forms_or_docs": ["PULSE Reference (if issued)", "Factual Timeline"],
                "statute_ref": "Prosecution of Offences Act 1974",
                "min_months": 4.0,
                "typical_months": 12.0,
                "max_months": 24.0,
                "gate_note": "DPP retains sole charging discretion.",
            },
            {
                "step_no": 3,
                "phase": "District / Circuit Criminal Court Trial",
                "action": "Book of Evidence served, trial/plea, sentencing, potential Victim Impact Statement & compensation order.",
                "forms_or_docs": ["Victim Impact Statement (if invited)"],
                "statute_ref": "Criminal Justice Act 1993 s.6",
                "min_months": 6.0,
                "typical_months": 18.0,
                "max_months": 36.0,
                "gate_note": "Consider cross-border PSNI ↔ Garda mutual legal assistance if relevant.",
            },
        ],
    },
    "roi_dsp_disability_allowance_s301_swao_oral": {
        "track_id": "roi_dsp_disability_allowance_s301_swao_oral",
        "label": "ROI Disability Allowance — s.210 Application, s.301 Revision & s.311 SWAO Oral Appeal",
        "jurisdiction": "ROI",
        "track_kind": "administrative_tribunal",
        "forum": "Department of Social Protection (DSP Longford) → Social Welfare Appeals Office (SWAO)",
        "currency": "EUR",
        "monetary_jurisdiction": "Statutory weekly Disability Allowance + €175/wk rehabilitative earnings disregard + arrears from claim date",
        "limitation_summary": "21 days to lodge SWAO appeal from refusal decision (late appeals accepted on reasonable cause); s.301 revision open on new/overlooked medical facts",
        "key_statutes": [
            "Social Welfare Consolidation Act 2005 (ss. 210, 301, 311, 317-318, 327)",
            "Social Welfare (Appeals) Regulations 1998 (S.I. No. 108/1998)",
            "Irish Human Rights and Equality Commission Act 2014 s. 42 (Public Sector Duty)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "DA1 Application, ICD-10/ICD-11 Medical Report & Prescription/Device Box",
                "action": "Assemble DA1 + treating GP/specialist medical report specifying ICD-10/ICD-11 codes (e.g. F43.12 / 6B41 c-PTSD, TBI, Endometriosis), >=12-month substantial restriction in suitable work, and documented medical devices/medications in the prescription box.",
                "forms_or_docs": ["Form DA1 (Draft)", "GP/Specialist Medical Report", "Trauma-to-s.210 Functional Statement"],
                "statute_ref": "Social Welfare Consolidation Act 2005 s. 210",
                "min_months": 1.5,
                "typical_months": 3.0,
                "max_months": 5.0,
                "gate_note": "No automated submission — claimant/advocate review required.",
            },
            {
                "step_no": 2,
                "phase": "Simultaneous s. 301 Deciding Officer Revision & s. 311 SWAO Appeal Notice",
                "action": "If refused on initial desk-medical review, request DSP s. 301 revision with supplemental functional/trauma corroboration (~22-23% revised pre-hearing) AND lodge SWAO appeal explicitly electing an oral hearing.",
                "forms_or_docs": ["s. 301 Revision Submission", "SWAO Oral Appeal Notice", "FOI/GDPR Medical Assessor Opinion Request"],
                "statute_ref": "SWCA 2005 ss. 301 & 311; FOI Act 2014",
                "min_months": 1.0,
                "typical_months": 2.5,
                "max_months": 4.5,
                "gate_note": "Always request the DSP Medical Assessor's opinion under GDPR Art. 15 / FOI to rebut point-by-point.",
            },
            {
                "step_no": 3,
                "phase": "SWAO Oral Hearing, Chief Appeals Officer s. 318 Review / High Court s. 327",
                "action": "Attend independent SWAO Appeals Officer oral hearing (~62% oral-hearing overturn rate); if error of fact/law remains, invoke s. 317/318 Chief Appeals Officer revision, Ombudsman complaint, or s. 327 High Court point-of-law appeal.",
                "forms_or_docs": ["Oral Hearing Submission Bundle", "Remedial Statutory Construction Note"],
                "statute_ref": "SWCA 2005 ss. 311, 317-318, 327",
                "min_months": 2.5,
                "typical_months": 5.0,
                "max_months": 9.0,
                "gate_note": "Successful appeal backdates arrears to original claim date.",
            },
        ],
    },
    "ni_dfc_pip_mr_and_appeals_service_ni": {
        "track_id": "ni_dfc_pip_mr_and_appeals_service_ni",
        "label": "NI Personal Independence Payment (Comparative Parallel) — DfC MR & Appeals Service NI",
        "jurisdiction": "NI",
        "track_kind": "administrative_tribunal",
        "forum": "Department for Communities (DfC NI) → The Appeals Service Northern Ireland (TAS NI)",
        "currency": "GBP",
        "monetary_jurisdiction": "Non-means-tested Daily Living (Standard/Enhanced) + Mobility (Standard/Enhanced) + NI Welfare Supplementary Payments where applicable",
        "limitation_summary": "1 month for Mandatory Reconsideration (extendable up to 13 months on good cause under S.R. 2016 No. 221); 1 month from MR Notice to lodge TAS NI appeal",
        "key_statutes": [
            "Personal Independence Payment Regulations (Northern Ireland) 2016 (S.R. 2016 No. 217, Regs 4(2A), 7, 8-10)",
            "UC, PIP, JSA and ESA (Decisions and Appeals) Regulations (Northern Ireland) 2016 (S.R. 2016 No. 221)",
            "Social Security (Ireland) Order (Northern Ireland) 2019 (S.R. 2019 No. 77 — CTA Convention)",
            "Disability Discrimination Act 1995 (NI as amended — NEVER GB Equality Act 2010)",
        ],
        "steps": [
            {
                "step_no": 1,
                "phase": "DfC NI PIP Initiation & PIP2 Functional Reliability Evidence",
                "action": "Initiate claim with DfC NI (zero GP fit note required) and map functional barriers to the 12 Daily Living + 2 Mobility activities under Reg. 4(2A) (safely, acceptably, repeatedly, reasonable time) and Reg. 7 (>50% of days); attach any cross-border ROI DA medical report.",
                "forms_or_docs": ["PIP2 How Your Disability Affects You (Draft)", "Cross-Border ROI Medical Report Copy"],
                "statute_ref": "S.R. 2016 No. 217 Regs 4(2A), 7; S.R. 2010 No. 55",
                "min_months": 1.5,
                "typical_months": 3.5,
                "max_months": 6.0,
                "gate_note": "Comparative NI statutory reference parallel; automated_submission_allowed = False.",
            },
            {
                "step_no": 2,
                "phase": "DfC Mandatory Reconsideration & PA4 Assessor Report Audit",
                "action": "Request PA4 consultation report and lodge Mandatory Reconsideration challenging descriptor under-scoring against Reg. 4(2A) reliability criteria.",
                "forms_or_docs": ["PA4 Audit Matrix", "Mandatory Reconsideration Request"],
                "statute_ref": "S.R. 2016 No. 221 Regs 5-7",
                "min_months": 1.0,
                "typical_months": 2.0,
                "max_months": 3.5,
                "gate_note": "Engage Advice NI / Law Centre NI / Independent Welfare Changes Helpline early.",
            },
            {
                "step_no": 3,
                "phase": "Appeals Service NI (TAS) Oral Hearing & Social Security Commissioner",
                "action": "Lodge NOA1(SS) electing an in-person oral hearing before independent legally/medically/disability-qualified TAS NI panel (~66% in-person PIP win rate; ~72% with representation); point-of-law appeal lies to NI Social Security Commissioner.",
                "forms_or_docs": ["Form NOA1(SS) (Draft)", "Written Representative Submission"],
                "statute_ref": "S.R. 2016 No. 221; Public Services Ombudsman Act (NI) 2016 (maladministration)",
                "min_months": 2.5,
                "typical_months": 4.5,
                "max_months": 8.0,
                "gate_note": "Strictly NI jurisdiction — zero GB DWP or Equality Act 2010 citations.",
            },
        ],
    },
}

# ---------------------------------------------------------------------------
# 2. Indicative Statutory Maximum Criminal Convictions (Reference Only)
# ---------------------------------------------------------------------------

CRIMINAL_CONVICTION_MAXIMA: list[dict[str, Any]] = [
    # --- Northern Ireland (Primary) ---
    {
        "id": "ni_harassment_fear_violence",
        "jurisdiction": "NI",
        "offence": "Putting People in Fear of Violence / Stalking-Harassment",
        "statute": "Protection from Harassment (NI) Order 1997, Art. 6",
        "summary_max_months": 6,
        "indictable_max_years": 5.0,
        "max_fine": "Unlimited (indictment) / £5,000 statutory max (summary)",
        "ancillary_orders": ["Restraining Order (Art. 7)", "Compensation Order", "Criminal Costs"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "ni_breach_injunction_harassment",
        "jurisdiction": "NI",
        "offence": "Breach of Civil Harassment Injunction (without reasonable excuse)",
        "statute": "Protection from Harassment (NI) Order 1997, Art. 5(6)",
        "summary_max_months": 6,
        "indictable_max_years": 5.0,
        "max_fine": "Unlimited (indictment) / Statutory max (summary)",
        "ancillary_orders": ["Arrest Warrant (Art. 5(3)-(5))", "Extended Restraining Order"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "ni_harassment_basic",
        "jurisdiction": "NI",
        "offence": "Harassment (Course of Conduct)",
        "statute": "Protection from Harassment (NI) Order 1997, Art. 4",
        "summary_max_months": 6,
        "indictable_max_years": 2.0,
        "max_fine": "Unlimited (indictment) / Statutory max (summary)",
        "ancillary_orders": ["Restraining Order (Art. 7)", "Compensation Order"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "ni_fraud_false_rep",
        "jurisdiction": "NI",
        "offence": "Fraud by False Representation / Abuse of Position",
        "statute": "Fraud Act 2006, ss.1, 2, 4 (extends to NI)",
        "summary_max_months": 6,
        "indictable_max_years": 10.0,
        "max_fine": "Unlimited (indictment)",
        "ancillary_orders": ["POCA 2002 Confiscation Order", "Director Disqualification (up to 15 yrs)", "Compensation Order"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "ni_false_accounting",
        "jurisdiction": "NI",
        "offence": "False Accounting",
        "statute": "Theft Act (NI) 1969, s.17",
        "summary_max_months": 6,
        "indictable_max_years": 7.0,
        "max_fine": "Unlimited (indictment)",
        "ancillary_orders": ["POCA 2002 Confiscation", "Director Disqualification"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "ni_perjury",
        "jurisdiction": "NI",
        "offence": "Perjury",
        "statute": "Perjury (NI) Order 1979, Art. 3",
        "summary_max_months": 6,
        "indictable_max_years": 7.0,
        "max_fine": "Unlimited (indictment)",
        "ancillary_orders": ["Costs Order", "Referral for Civil Contempt/Set-Aside Review"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "ni_perverting_justice",
        "jurisdiction": "NI",
        "offence": "Perverting the Course of Justice / Witness Intimidation",
        "statute": "Common law (NI) / Criminal Justice (NI) Order",
        "summary_max_months": 0,
        "indictable_max_years": 99.0,
        "max_fine": "Unlimited (Life maximum at common law; displayed as 99 for charting)",
        "ancillary_orders": ["Restraining Order", "Imprisonment (indictable-only)"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "ni_gbh_intent",
        "jurisdiction": "NI",
        "offence": "Wounding / GBH with Intent (if applicable physical harm)",
        "statute": "Offences Against the Person Act 1861, s.18",
        "summary_max_months": 0,
        "indictable_max_years": 99.0,
        "max_fine": "Unlimited (Life maximum; displayed as 99 for charting)",
        "ancillary_orders": ["Restraining Order", "Extended Custodial Sentence Review"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "ni_computer_misuse",
        "jurisdiction": "NI",
        "offence": "Unauthorised Access / Acts Impairing Computer Systems",
        "statute": "Computer Misuse Act 1990, ss.1 & 3 (extends to NI)",
        "summary_max_months": 6,
        "indictable_max_years": 10.0,
        "max_fine": "Unlimited (indictment)",
        "ancillary_orders": ["Forfeiture / Destruction Order", "Serious Crime Prevention Order"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    # --- Republic of Ireland (Secondary / Cross-Border) ---
    {
        "id": "roi_harassment_stalking",
        "jurisdiction": "ROI",
        "offence": "Harassment / Stalking (post-2023 amendment)",
        "statute": "Non-Fatal Offences Against the Person Act 1997, s.10 (as amended by CJ(MO) Act 2023)",
        "summary_max_months": 12,
        "indictable_max_years": 10.0,
        "max_fine": "Unlimited (indictment) / Class A €5,000 (summary)",
        "ancillary_orders": ["Restraining / Prohibition Order (s.10(3))", "Compensation Order (s.6 CJA 1993)"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "roi_assault_harm",
        "jurisdiction": "ROI",
        "offence": "Assault Causing Harm (incl. aggravated / non-fatal harm)",
        "statute": "Non-Fatal Offences Against the Person Act 1997, s.3 (as amended 2023)",
        "summary_max_months": 12,
        "indictable_max_years": 10.0,
        "max_fine": "Unlimited (indictment) / Class A €5,000 (summary)",
        "ancillary_orders": ["Compensation Order (s.6 CJA 1993)", "Binding Over Order"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "roi_deception_fraud",
        "jurisdiction": "ROI",
        "offence": "Making Gain or Causing Loss by Deception / False Accounting",
        "statute": "Criminal Justice (Theft and Fraud Offences) Act 2001, ss.6 & 10",
        "summary_max_months": 12,
        "indictable_max_years": 10.0,
        "max_fine": "Unlimited (indictment)",
        "ancillary_orders": ["Compensation Order", "Director Disqualification (Companies Act 2014)"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "roi_perjury",
        "jurisdiction": "ROI",
        "offence": "Perjury",
        "statute": "Criminal Justice (Perjury and Related Offences) Act 2021, s.2",
        "summary_max_months": 12,
        "indictable_max_years": 10.0,
        "max_fine": "€100,000 (indictment) / Class B €4,000 (summary)",
        "ancillary_orders": ["Costs & Related Civil Set-Aside Review"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "roi_information_systems",
        "jurisdiction": "ROI",
        "offence": "Unauthorised Access / Interference with Information Systems",
        "statute": "Criminal Justice (Offences Relating to Information Systems) Act 2017, ss.2-5",
        "summary_max_months": 12,
        "indictable_max_years": 5.0,
        "max_fine": "Unlimited (indictment; up to 10 yrs for critical infrastructure)",
        "ancillary_orders": ["Forfeiture Order", "Compensation Order"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    # --- UK England & Wales (for the 1 UK-ENG catalog entry) ---
    {
        "id": "uk_eng_stalking_fear",
        "jurisdiction": "UK-ENG",
        "offence": "Stalking Involving Fear of Violence / Serious Alarm",
        "statute": "Protection from Harassment Act 1997, s.4A (E&W)",
        "summary_max_months": 12,
        "indictable_max_years": 10.0,
        "max_fine": "Unlimited",
        "ancillary_orders": ["Restraining Order (s.5)", "Stalking Protection Order"],
        "reference_only": True,
        "analyst_review_required": True,
    },
    {
        "id": "uk_eng_fraud",
        "jurisdiction": "UK-ENG",
        "offence": "Fraud by False Representation / Abuse of Position",
        "statute": "Fraud Act 2006, ss.1, 2, 4 (E&W)",
        "summary_max_months": 12,
        "indictable_max_years": 10.0,
        "max_fine": "Unlimited",
        "ancillary_orders": ["POCA 2002 Confiscation", "Director Disqualification (up to 15 yrs)"],
        "reference_only": True,
        "analyst_review_required": True,
    },
]

# ---------------------------------------------------------------------------
# 3. Civil Reward Ceilings (Currency-Locked GBP / EUR)
# ---------------------------------------------------------------------------

UK_ENG_JUDICIAL_COLLEGE_BRACKETS: dict[str, dict[str, Any]] = {
    "severe_psychiatric_cptsd": {
        "currency": "GBP",
        "low": 43000.0,
        "high": 115000.0,
        "severity_band": "severe",
        "source": "E&W Judicial College Guidelines (indicative PTSD / psychiatric)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "moderate_psychiatric_anxiety_depression": {
        "currency": "GBP",
        "low": 19000.0,
        "high": 54000.0,
        "severity_band": "moderate",
        "source": "E&W Judicial College Guidelines (indicative psychiatric)",
        "reference_only": True,
        "analyst_review_required": True,
    },
    "equality_act_vento_upper": {
        "currency": "GBP",
        "low": 35200.0,
        "high": 58700.0,
        "severity_band": "upper",
        "source": "UK-ENG ONLY: Equality Act 2010 / Vento Upper Band (indicative)",
        "reference_only": True,
        "analyst_review_required": True,
    },
}

FORUM_CIVIL_CEILINGS: dict[str, dict[str, Any]] = {
    "NI": {
        "currency": "GBP",
        "county_court_cap": 30000.0,
        "high_court_cap": None,
        "tribunal_cap_note": "OITFET (DDA 1995 NI) compensatory award uncapped + Vento injury to feelings",
        "aggravated_exemplary_note": "Aggravated/exemplary damages available in exceptional oppressive/arbitrary conduct cases (Rookes v Barnard principles).",
    },
    "ROI": {
        "currency": "EUR",
        "district_court_cap": 15000.0,
        "circuit_court_cap": 75000.0,
        "circuit_court_pi_cap": 60000.0,
        "high_court_cap": None,
        "tribunal_cap_note": "Equal Status up to €15,000; Employment Equality up to 2 yrs pay / €40,000",
        "aggravated_exemplary_note": "Aggravated/punitive damages available at High Court level in exceptional bad-faith conduct (Conway v INTO principles).",
    },
    "UK-ENG": {
        "currency": "GBP",
        "county_court_cap": None,
        "high_court_cap": None,
        "tribunal_cap_note": "UK-ENG Employment Tribunal (Equality Act 2010) uncapped compensatory + Vento",
        "aggravated_exemplary_note": "Aggravated/exemplary damages require exceptional circumstances (E&W only).",
    },
}


def _norm_jur(jurisdiction: str) -> str:
    tok = (jurisdiction or "").strip().upper().replace(" ", "_")
    if tok in {"NI", "UK-NIR", "NORTHERN_IRELAND", "NI_PRIMARY"}:
        return "NI"
    if tok in {"ROI", "IE", "IRELAND", "REPUBLIC_OF_IRELAND"}:
        return "ROI"
    if tok in {"UK-ENG", "ENG", "ENGLAND", "E&W"}:
        return "UK-ENG"
    if "UK-NIR" in tok:
        return "NI"
    if "IE" in tok:
        return "ROI"
    return "NI"


def list_application_tracks(*, jurisdiction: str | None = None, track_kind: str | None = None) -> list[dict[str, Any]]:
    norm = _norm_jur(jurisdiction) if jurisdiction else None
    out: list[dict[str, Any]] = []
    for t in APPLICATION_PROCEDURAL_TRACKS.values():
        if norm and t["jurisdiction"] != norm:
            continue
        if track_kind and t["track_kind"] != track_kind:
            continue
        tot_min = round(sum(float(s["min_months"]) for s in t["steps"]), 2)
        tot_typ = round(sum(float(s["typical_months"]) for s in t["steps"]), 2)
        tot_max = round(sum(float(s["max_months"]) for s in t["steps"]), 2)
        out.append(
            {
                **t,
                "total_min_months": tot_min,
                "total_typical_months": tot_typ,
                "total_max_months": tot_max,
                "reference_only": True,
                "analyst_review_required": True,
                "automated_submission_allowed": False,
            }
        )
    return out


def generate_draft_application_plan(
    jurisdiction: str = "NI",
    track_type: str = "ni_high_court_kbd",
    *,
    case_id: str = "",
    event_date_iso: str | None = None,
    date_of_knowledge_iso: str | None = None,
) -> dict[str, Any]:
    track = APPLICATION_PROCEDURAL_TRACKS.get(track_type)
    if track is None:
        norm = _norm_jur(jurisdiction)
        fallback_key = {
            "NI": "ni_high_court_kbd",
            "ROI": "roi_piab_high_court",
            "UK-ENG": "uk_eng_civil_et",
        }.get(norm, "ni_high_court_kbd")
        track = APPLICATION_PROCEDURAL_TRACKS[fallback_key]

    guard = validate_ni_statutory_citation(track["jurisdiction"], track["key_statutes"])

    limitation: dict[str, Any] | None = None
    if event_date_iso and track["track_kind"] == "civil" and track["jurisdiction"] in {"NI", "ROI"}:
        try:
            limitation = compute_limitation_deadlines(
                track["jurisdiction"],
                event_date_iso,
                cause_type="personal_injury",
                date_of_knowledge_iso=date_of_knowledge_iso,
            )
        except Exception:
            limitation = None

    cum_min = 0.0
    cum_typ = 0.0
    cum_max = 0.0
    timeline_steps: list[dict[str, Any]] = []
    for step in track["steps"]:
        start_typ = round(cum_typ, 2)
        cum_min += float(step["min_months"])
        cum_typ += float(step["typical_months"])
        cum_max += float(step["max_months"])
        timeline_steps.append(
            {
                **step,
                "start_typical_month": start_typ,
                "end_typical_month": round(cum_typ, 2),
                "cumulative_min_months": round(cum_min, 2),
                "cumulative_max_months": round(cum_max, 2),
            }
        )

    return {
        "ok": True,
        "model_version": REFERENCE_MODEL_VERSION,
        "case_id": case_id,
        "track_id": track["track_id"],
        "label": track["label"],
        "jurisdiction": track["jurisdiction"],
        "track_kind": track["track_kind"],
        "forum": track["forum"],
        "currency": track["currency"],
        "monetary_jurisdiction": track["monetary_jurisdiction"],
        "limitation_summary": track["limitation_summary"],
        "limitation_check": limitation,
        "statutory_guard": guard,
        "key_statutes": track["key_statutes"],
        "total_min_months": round(cum_min, 2),
        "total_typical_months": round(cum_typ, 2),
        "total_max_months": round(cum_max, 2),
        "steps": timeline_steps,
        "reference_only": True,
        "analyst_review_required": True,
        "automated_submission_allowed": False,
    }


def get_brackets_for_jurisdiction(jurisdiction: str) -> dict[str, dict[str, Any]]:
    norm = _norm_jur(jurisdiction)
    if norm == "ROI":
        return ROI_JC_PI_GUIDELINES_BRACKETS
    if norm == "UK-ENG":
        return UK_ENG_JUDICIAL_COLLEGE_BRACKETS
    return NI_GREEN_BOOK_6TH_ED_BRACKETS


def compute_civil_reward_summary(
    jurisdiction: str,
    selected_heads: Sequence[str] | None = None,
    *,
    special_damages_total: float = 0.0,
    aggravated_uplift_pct: float = 0.0,
) -> dict[str, Any]:
    norm = _norm_jur(jurisdiction)
    brackets = get_brackets_for_jurisdiction(norm)
    forum_ceiling = FORUM_CIVIL_CEILINGS.get(norm, FORUM_CIVIL_CEILINGS["NI"])
    currency = str(forum_ceiling["currency"])

    keys = list(selected_heads) if selected_heads else list(brackets.keys())
    rows: list[dict[str, Any]] = []
    general_low = 0.0
    general_high = 0.0
    for key in keys:
        item = brackets.get(key)
        if not item:
            continue
        low = float(item["low"])
        high = float(item["high"])
        mid = round((low + high) / 2.0, 2)
        general_low += low
        general_high += high
        rows.append(
            {
                "head_key": key,
                "currency": item["currency"],
                "low": low,
                "midpoint": mid,
                "high": high,
                "severity_band": item["severity_band"],
                "source": item["source"],
                "reference_only": True,
                "analyst_review_required": True,
            }
        )

    specials = max(float(special_damages_total or 0.0), 0.0)
    uplift_pct = min(max(float(aggravated_uplift_pct or 0.0), 0.0), 50.0)
    general_mid = round((general_low + general_high) / 2.0, 2)
    uplift_high = round(general_high * (uplift_pct / 100.0), 2)

    return {
        "ok": True,
        "model_version": REFERENCE_MODEL_VERSION,
        "jurisdiction": norm,
        "currency": currency,
        "forum_ceiling": forum_ceiling,
        "selected_heads": rows,
        "available_head_keys": list(brackets.keys()),
        "general_damages_low": round(general_low, 2),
        "general_damages_midpoint": general_mid,
        "general_damages_high": round(general_high, 2),
        "aggravated_uplift_pct": uplift_pct,
        "aggravated_uplift_high": uplift_high,
        "special_damages_total": round(specials, 2),
        "combined_low": round(general_low + specials, 2),
        "combined_midpoint": round(general_mid + specials, 2),
        "combined_maximum_indicative": round(general_high + uplift_high + specials, 2),
        "reference_only": True,
        "analyst_review_required": True,
        "automated_submission_allowed": False,
        "disclaimer": (
            "Indicative non-binding reference range only. Courts apply holistic overlap/totality "
            "discounts rather than raw arithmetic stacking. Verify with a qualified NI/ROI solicitor."
        ),
    }


def get_criminal_conviction_matrix(
    *,
    jurisdiction: str | None = None,
    offence_filter: str | None = None,
) -> dict[str, Any]:
    norm = _norm_jur(jurisdiction) if jurisdiction and jurisdiction.upper() != "ALL" else None
    needle = (offence_filter or "").strip().lower()
    rows: list[dict[str, Any]] = []
    for row in CRIMINAL_CONVICTION_MAXIMA:
        if norm and row["jurisdiction"] != norm:
            continue
        if needle and needle not in row["offence"].lower() and needle not in row["statute"].lower():
            continue
        rows.append(dict(row))
    return {
        "ok": True,
        "model_version": REFERENCE_MODEL_VERSION,
        "jurisdiction_filter": norm or "ALL",
        "count": len(rows),
        "items": rows,
        "reference_only": True,
        "analyst_review_required": True,
        "automated_submission_allowed": False,
        "disclaimer": (
            "Indicative statutory maximum penalties only. Charging decisions and prosecutorial "
            "discretion rest solely with PPS NI / DPP / CPS."
        ),
    }


__all__ = [
    "APPLICATION_PROCEDURAL_TRACKS",
    "CRIMINAL_CONVICTION_MAXIMA",
    "FORUM_CIVIL_CEILINGS",
    "REFERENCE_MODEL_VERSION",
    "UK_ENG_JUDICIAL_COLLEGE_BRACKETS",
    "compute_civil_reward_summary",
    "generate_draft_application_plan",
    "get_brackets_for_jurisdiction",
    "get_criminal_conviction_matrix",
    "list_application_tracks",
]
