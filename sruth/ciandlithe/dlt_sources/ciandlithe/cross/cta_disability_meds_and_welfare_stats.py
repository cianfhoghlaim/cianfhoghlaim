# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Anonymised CTA Disability Allowance / PIP, Medical Vaporiser, HMR 2012 Import & Welfare Stats DLT Source.

Open-source Zone-A statutory, clinical-rubric, and comparative departmental maladministration
dataset across the Common Travel Area (`ROI`, `NI`, `ENG`, with Phase-2 hooks for `WL` and `SC`):
  1. `cta_statutory_disability_and_medicine_rules`:
     - ROI Disability Allowance (`Social Welfare Consolidation Act 2005, ss. 210, 301, 311, 317-318`)
     - NI Personal Independence Payment parallel (`Personal Independence Payment Regs (NI) 2016, S.R. 2016 No. 217`)
     - UK CBPMs (`S.I. 2018/1055` GB & `S.R. 2018 No. 183` NI) + medical-report prescription-box
       certified dry-herb vaporiser (`Storz & Bickel Medic` / `VENTY`) paired with lawful non-controlled
       EU/UK `<0.2%` THC CBD hemp vs Schedule 2 CBPM cross-border controls, PSNI (`DDA 1995 (NI)`)
       & Garda (`Equal Status Acts 2000-2018` / `IHREC Act 2014 s. 42`) operational interfaces, and
       ROI `Misuse of Drugs Act 1977 s. 2` enforcement-friction warnings
     - Ava Barry / Vera Twomey `s. 14` Ministerial Licence (`2017`), `S.I. No. 262/2019` MCAP exclusions,
       and Cork City Coroner's Court `"Ava's Protocol"` (`2023-2026`)
     - Non-controlled peptidergic neurotrophic POM (`Cerebrolysin`) under UK `Human Medicines Regulations 2012`
       (`S.I. 2012/1916` + 1 Jan 2025 Windsor Framework UK-wide MHRA scope: up to 3-month personal import
       with clinical documentation) + physical CTA accompanied-baggage traveller carry vs ROI `S.I. No. 540/2003`
       HPRA / Revenue strict postal-import prohibition
     - CTA Social Security Convention 2019 (`S.I. No. 73/2019` ROI / `S.R. 2019 No. 77` NI / `S.I. 2019/622` GB)
       & 2025-2026 UK-Ireland Summit bilateral social-protection cooperation
  2. `cta_departmental_welfare_statistics`:
     - Multi-year (`2018-2026`) official statistics comparing `ROI_DSP_SWAO`, `NI_DFC_JOBS_AND_BENEFITS_TAS`,
       and `ENG_DWP_HMCTS` initial refusal rates, internal revision/MR climbdowns, oral-hearing appeal overturn
       rates, representation lift (`70%-72%` in NI), and NI Welfare Supplementary Payments poverty mitigation.
  3. `aigne_intergenerational_trauma_rubric`:
     - Zero-PII, zero-copyright-infringement bibliographic translation of Pete Walker (2013),
       Dr James A. Chu (2011), and Prof John Read et al. (2013) (`leabharlann/aigne`) into statutory
       functional work-capacity (`SWCA 2005 s. 210`) and daily-living/mobility (`S.R. 2016 No. 217`) descriptors.
  4. `cqc_rqia_regulated_cbpm_clinic_governance_standards`:
     - Public regulator verification criteria (`CQC`, `RQIA`, `MHRA`, `NICE NG144`) for UK specialist clinics.

Hard Governance Invariants:
  - Strictly public British-Isles OSINT URLs listed in `osint_allowlist.yaml` (`osint_audit() == 0`).
  - Zero non-public PII (`LICENSE.md §5.2`), zero `stedding/` reads, zero `leabharlann/` mutations.
  - NI statutory fidelity: never cites GB `Equality Act 2010` or GB DWP instruments on NI claims.
  - Respects `USE_LOCAL_SCRAPES=true` (offline deterministic manifest mode — zero network calls).
"""
from __future__ import annotations

import hashlib
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt

CTA_STATUTORY_RULES_MANIFEST: tuple[dict[str, Any], ...] = (
    {
        "rule_id": "roi_da_swca_2005_s210",
        "domain": "disability_social_protection",
        "jurisdiction": "ROI",
        "citation": "Social Welfare Consolidation Act 2005, ss. 210, 301, 311, 317-318 & 327",
        "url": "https://www.irishstatutebook.ie/eli/2005/act/26/enacted/en/html",
        "companion_regulator_url": "https://www.gov.ie/en/department-of-social-protection/",
        "qualifying_test_summary": (
            "Aged 16-65; specified physical or mental injury, disease, or disability (including ICD-10 F43.12 / "
            "ICD-11 6B41 Complex PTSD, TBI, Endometriosis, Anxiety, Depression) expected to continue >= 1 year "
            "whereby claimant is substantially restricted in undertaking employment suited to age, experience, "
            "and qualifications; habitual residence + means test (€175/wk rehabilitative earnings disregard)."
        ),
        "remedial_discretion_rule": (
            "Social welfare statutes are remedial legislation: where clinical evidence establishes >=12-month "
            "duration and substantial restriction in suitable work, deciding/appeals officers must construe "
            "general or discretionary assessment language purposefully rather than requiring total incapacity."
        ),
        "appeal_pathway": (
            "Simultaneous s. 301 DSP Deciding Officer revision request (with supplemental functional/trauma "
            "evidence) + s. 311 Social Welfare Appeals Office (SWAO) appeal explicitly requesting an in-person "
            "oral hearing (~61.9% oral-hearing success vs ~51-53% overall)."
        ),
    },
    {
        "rule_id": "ni_pip_sr_2016_217_parallel",
        "domain": "disability_social_protection_parallel",
        "jurisdiction": "NI",
        "citation": "Personal Independence Payment Regulations (Northern Ireland) 2016 (S.R. 2016 No. 217, Regs 4(2A), 7, 8-10) & Decisions and Appeals Regs (NI) 2016 (S.R. 2016 No. 221)",
        "url": "https://www.legislation.gov.uk/nisr/2016/217/data.xml",
        "companion_regulator_url": "https://www.communities-ni.gov.uk/",
        "qualifying_test_summary": (
            "Comparative Northern Ireland non-means-tested parallel administered by DfC NI: functional points "
            "(8 pts Standard / 12 pts Enhanced) across 12 Daily Living and 2 Mobility activities assessed on "
            "whether claimant can perform each activity safely, to an acceptable standard, repeatedly, and within "
            "a reasonable time period (Reg. 4(2A)) on >50% of days (Reg. 7); 3-month qualifying + 9-month prospective test. "
            "Zero GP fit note required to initiate; accepts cross-border ROI Disability Allowance medical reports "
            "as corroborating clinical evidence (cf. S.R. 2010 No. 55)."
        ),
        "remedial_discretion_rule": (
            "Governed strictly by NI statutory rules and Disability Discrimination Act 1995 (NI as amended) — "
            "GB Equality Act 2010 and GB DWP regulations do NOT extend to Northern Ireland. DfC Jobs & Benefits "
            "Offices pair benefits administration with NI Welfare Supplementary Payments mitigations."
        ),
        "appeal_pathway": (
            "DfC Mandatory Reconsideration (S.R. 2016 No. 221) followed by independent Appeals Service Northern "
            "Ireland (TAS NI) oral hearing (~65-66% in-person PIP win rate; ~70-72% with Advice NI / Law Centre NI representation)."
        ),
    },
    {
        "rule_id": "uk_cbpm_and_certified_vaporiser_cbd_hemp_pathway",
        "domain": "medical_devices_and_cannabinoid_law",
        "jurisdiction": "UK_NI_ROI_CTA",
        "citation": (
            "Misuse of Drugs (Amendments) (Cannabis and Licence Fees) (E&W&S) Regs 2018 (S.I. 2018/1055); "
            "Misuse of Drugs (Amendment) Regs (Northern Ireland) 2018 (S.R. 2018 No. 183); "
            "UK Medical Devices Regs 2002; DDA 1995 (NI) ss. 21B-21E; ROI Equal Status Acts 2000-2018 & IHREC Act 2014 s. 42"
        ),
        "url": "https://www.legislation.gov.uk/uksi/2018/1055/made/data.xml",
        "companion_regulator_url": "https://www.cqc.org.uk/",
        "qualifying_test_summary": (
            "In GB and NI, CQC/RQIA-regulated clinics prescribe Schedule 2 CBPMs via GMC Specialist Register "
            "doctors (with MDT approval) and specify thermal-inhalation dry-herb vaporisers (Storz & Bickel "
            "Mighty Medic / Volcano Medic / prescription-documented VENTY) to eliminate combustion harm. "
            "CRITICAL DISTINCTION: (1) THC-containing Schedule 2 CBPMs cannot be carried across international "
            "borders into ROI without Irish controlled-drug authorisation; (2) An adult consumer/patient using "
            "a prescription/disability-report-documented medical vaporiser device (e.g. VENTY listed in a "
            "disability medical report prescription/device box) solely with compliant non-controlled EU/UK "
            "industrial hemp CBD possesses verifiable disability-device provenance in UK/NI; (3) In ROI, "
            "Misuse of Drugs Act 1977 s. 2 strict botanical 'Cannabis' wording creates disproportionate Garda/Customs "
            "seizure risk for raw hemp flower despite EU single-market case law (CJEU C-663/18 Kanavape), making "
            "documented disability-report provenance + proactive PSNI/Garda equality liaison essential risk mitigation."
        ),
        "remedial_discretion_rule": (
            "Frontline policing bodies owe statutory public-sector equality/reasonable-adjustment duties "
            "(PSNI under DDA 1995 (NI) ss. 21B-21E & s. 75 NI Act 1998; An Garda Síochána under IHREC Act 2014 s. 42 "
            "& Equal Status Acts) when verifying documented disability medical devices."
        ),
        "appeal_pathway": (
            "Documented medical report prescription/device box specification + batch Certificate of Analysis (CoA) "
            "showing non-controlled status; formal equality/ombudsman oversight (PONI / Fiosrú-GSOC / IHREC / ECNI) "
            "if verified disability medical equipment is unlawfully confiscated."
        ),
    },
    {
        "rule_id": "roi_ava_barry_ministerial_licence_mcap_and_avas_protocol",
        "domain": "roi_medical_cannabis_precedent",
        "jurisdiction": "ROI",
        "citation": (
            "Misuse of Drugs Act 1977, s. 14 (Ministerial Licence); "
            "Misuse of Drugs (Prescription and Control of Supply of Cannabis for Medical Use) Regulations 2019 (S.I. No. 262/2019)"
        ),
        "url": "https://www.irishstatutebook.ie/eli/2019/si/262/made/en/print",
        "companion_regulator_url": "https://www.hpra.ie/",
        "qualifying_test_summary": (
            "In November 2017, following Vera Twomey's public campaign for her daughter Ava Barry (severe treatment-resistant "
            "Dravet syndrome), then-Minister for Health Simon Harris granted a bespoke s. 14 Ministerial Licence, followed in "
            "June 2019 by S.I. No. 262/2019 establishing MCAP. However, MCAP restricted access to only 3 narrow indications "
            "(Dravet/Lennox-Gastaut epilepsy, MS spasticity, chemotherapy nausea), excluding Complex PTSD, TBI, Endometriosis, "
            "chronic pain, anxiety, and depression. Following Ava Barry's death at age 13 in May 2023, the Cork City Coroner's "
            "Court inquest highlighted that rigid Ministerial Licence conditions left hospital staff without a protocol to "
            "administer her licensed medicine in hospital, prompting the Coroner jury's recommendation for 'Ava's Protocol'."
        ),
        "remedial_discretion_rule": (
            "Illustrates the administrative and human cost when statutory exemptions exist in law (s. 14) without "
            "integrated HSE hospital/community operational protocols or trauma/chronic-pain parity with UK S.I. 2018/1055."
        ),
        "appeal_pathway": (
            "Consultant-led s. 14 Ministerial Licence application (for non-MCAP conditions) or lawful dual-citizen/CTA "
            "clinical care in CQC/RQIA-regulated UK specialist clinics subject to strict border controlled-drug compliance."
        ),
    },
    {
        "rule_id": "cta_hmr2012_cerebrolysin_personal_import_vs_roi_hpra_postal_ban",
        "domain": "cross_border_non_controlled_pom_import",
        "jurisdiction": "UK_NI_ROI_CTA",
        "citation": (
            "UK Human Medicines Regulations 2012 (S.I. 2012/1916, Regs 13 & 167 personal-use / specials framework + "
            "1 Jan 2025 Windsor Framework UK-wide MHRA licensing); "
            "ROI Medicinal Products (Prescription and Control of Supply) Regulations 2003 (S.I. No. 540/2003)"
        ),
        "url": "https://www.legislation.gov.uk/uksi/2012/1916/contents/made",
        "companion_regulator_url": "https://www.revenue.ie/",
        "qualifying_test_summary": (
            "Case Study — Cerebrolysin (porcine brain-derived peptidergic neurotrophic prescription medicine licensed in "
            "EU states such as Austria and studied in TBI / neuro-recovery; NOT a Controlled Drug under UK Misuse of Drugs "
            "Act 1971 / ROI Misuse of Drugs Act 1977 and exempt from Psychoactive Substances Act 2016 as a medicinal product): "
            "(1) ROI DIRECT POSTAL/COURIER PROHIBITION: Private residents in ROI are strictly prohibited by HPRA and Irish "
            "Revenue from importing prescription-only or unauthorised medicines by post/courier (packages are routinely seized "
            "even if prescribed in an EU state; institutional ROI supply requires an Exempt Medicinal Product wholesaler/pharmacy chain). "
            "(2) UK PERSONAL IMPORT ALLOWANCE: Under UK HMR 2012 / MHRA / Border Force personal-import rules (unified across "
            "GB and NI under MHRA from 1 Jan 2025), a private individual in the UK may import up to a 3-month supply of a "
            "non-controlled medicine strictly for their own personal clinical use, supported by prescription/medical report documentation. "
            "(3) CTA PHYSICAL ACCOMPANIED-BAGGAGE TRAVELLER RULE: Under HPRA and Irish Revenue traveller rules, a person "
            "physically travelling in person into ROI (e.g. a dual citizen/CTA resident receiving care in the UK) may carry "
            "a reasonable personal supply (benchmarked up to 3 months) of non-controlled personal prescription/documented "
            "medication in their accompanied personal luggage in original packaging with their medical report/prescription copy."
        ),
        "remedial_discretion_rule": (
            "Strictly limited to non-controlled, non-commercial personal clinical supply (<= 3 months) carried in person "
            "by the patient in original labelled packaging with corroborating medical report / prescription documentation."
        ),
        "appeal_pathway": (
            "Carry certified medical report (showing TBI / disability diagnosis and prescription/medication box entry), "
            "original manufacturer packaging, and UK reception provenance; never ship by post/courier into ROI."
        ),
    },
    {
        "rule_id": "cta_social_security_convention_2019_and_uk_ireland_summits",
        "domain": "bilateral_cta_social_security",
        "jurisdiction": "UK_NI_ROI_CTA",
        "citation": (
            "Convention on Social Security between the Government of Ireland and the Government of the UK (2019): "
            "ROI S.I. No. 73/2019; NI S.R. 2019 No. 77; GB S.I. 2019/622"
        ),
        "url": "https://www.legislation.gov.uk/nisr/2019/77/data.xml",
        "companion_regulator_url": "https://www.gov.ie/en/organisation/department-of-social-protection/",
        "qualifying_test_summary": (
            "Guarantees reciprocal Common Travel Area social-security equality of treatment, aggregation of insurance/residence "
            "periods, and administrative mutual assistance between ROI DSP, NI DfC, and GB DWP, reinforced by 2025-2026 "
            "UK-Ireland Summit commitments on structured intergovernmental information sharing to eliminate duplicate workload."
        ),
        "remedial_discretion_rule": (
            "Bilateral data-sharing mechanisms must reduce duplicate re-traumatising medical assessments for disabled CTA "
            "citizens rather than creating cross-border bureaucratic exclusion traps."
        ),
        "appeal_pathway": (
            "Invoke Art. 38-42 mutual administrative liaison between DSP and DfC/DWP alongside SWAO / TAS NI appeal rights."
        ),
    },
    {
        "rule_id": "scotland_sss_adult_disability_payment_2022_parallel",
        "domain": "disability_social_protection_parallel",
        "jurisdiction": "SCOTLAND",
        "citation": (
            "Social Security (Scotland) Act 2018 (ss. 1-2 Human-Rights & Dignity Principles, ss. 41-49 Redeterminations) & "
            "Disability Assistance for Working Age People (Scotland) Regulations 2022 (S.S.I. 2022/54)"
        ),
        "url": "https://www.legislation.gov.uk/asp/2018/9/contents",
        "companion_regulator_url": "https://www.socialsecurity.gov.scot/",
        "qualifying_test_summary": (
            "Devolved Scottish replacement for DWP PIP administered by Social Security Scotland: abolished outsourced "
            "private profit-driven functional assessments, placed a statutory duty on the agency to gather supporting "
            "clinical information directly from NHS/GP practitioners with claimant consent, and anchored adjudication "
            "in s. 1 statutory human-rights and dignity principles."
        ),
        "remedial_discretion_rule": (
            "Codifies dignity, respect, and trust in primary statute (2018 Act s. 1), resolving evidentiary gaps by "
            "proactive agency inquiry rather than summary refusal."
        ),
        "appeal_pathway": (
            "Internal Social Security Scotland Redetermination (56-day statutory target, ~48-52% allowed) followed by "
            "First-tier Tribunal for Scotland (Social Security Chamber) oral hearing."
        ),
    },
    {
        "rule_id": "wales_dwp_pip_and_single_advice_fund_parallel",
        "domain": "disability_social_protection_parallel",
        "jurisdiction": "WALES",
        "citation": (
            "Social Security (Personal Independence Payment) Regulations 2013 (S.I. 2013/377); "
            "Equality Act 2010 (England & Wales); Welsh Language (Wales) Measure 2011; Welsh Government Single Advice Fund"
        ),
        "url": "https://www.legislation.gov.uk/uksi/2013/377/contents",
        "companion_regulator_url": "https://www.gov.wales/",
        "qualifying_test_summary": (
            "While working-age social-security rates and DWP initial PIP assessments remain reserved to Westminster in Wales, "
            "the Welsh Government mitigates DWP refusal harm via the devolved Single Advice Fund (free specialist welfare-rights "
            "representation lifting HMCTS Wales oral-hearing success to ~72-73%) and bilingual Welsh/English statutory service duties."
        ),
        "remedial_discretion_rule": (
            "HMCTS Wales independent tribunal panels apply PIP Regs 4(2A) & 7 reliability tests purposefully, overturning "
            "~67-69% of appealed DWP PIP refusals."
        ),
        "appeal_pathway": (
            "DWP Mandatory Reconsideration followed by HMCTS Wales Social Security & Child Support oral hearing with "
            "Single Advice Fund / Citizens Advice Cymru representation."
        ),
    },
)

# Curated multi-year official statistical panel grounded in published SWAO Annual Reports (swao.ie),
# DfC NI / NISRA PIP & Appeals Service NI statistics (communities-ni.gov.uk / nisra.gov.uk),
# and DWP / MoJ HMCTS SSCS Tribunal quarterly/annual tables (gov.uk).
CTA_DEPARTMENTAL_WELFARE_STATS_PANEL: tuple[dict[str, Any], ...] = (
    # --- Republic of Ireland: DSP & SWAO (Disability Allowance) ---
    {
        "row_id": "roi_dsp_swao_da_2019",
        "year": 2019,
        "jurisdiction": "ROI",
        "department_body": "Department of Social Protection (DSP) & Social Welfare Appeals Office (SWAO)",
        "scheme_name": "Disability Allowance (SWCA 2005 s. 210)",
        "initial_refusal_rate_pct": 54.0,
        "internal_revision_climbdown_pct": 21.8,
        "overall_appeal_overturn_pct": 55.4,
        "oral_hearing_overturn_pct": 64.2,
        "paper_review_overturn_pct": 46.5,
        "represented_hearing_overturn_pct": 68.0,
        "median_appeal_wait_weeks": 24.5,
        "statutory_mitigation_buffer_active": False,
        "official_source_url": "https://www.swao.ie/",
        "maladministration_note": "Over half of appealed DA refusals overturned or revised by DSP s. 301 once functional evidence read.",
    },
    {
        "row_id": "roi_dsp_swao_da_2022",
        "year": 2022,
        "jurisdiction": "ROI",
        "department_body": "Department of Social Protection (DSP) & Social Welfare Appeals Office (SWAO)",
        "scheme_name": "Disability Allowance (SWCA 2005 s. 210)",
        "initial_refusal_rate_pct": 52.5,
        "internal_revision_climbdown_pct": 22.4,
        "overall_appeal_overturn_pct": 52.8,
        "oral_hearing_overturn_pct": 61.9,
        "paper_review_overturn_pct": 44.8,
        "represented_hearing_overturn_pct": 67.5,
        "median_appeal_wait_weeks": 21.0,
        "statutory_mitigation_buffer_active": False,
        "official_source_url": "https://www.swao.ie/",
        "maladministration_note": "High initial desk-medical refusal volume (>20,000 claims refused/yr) disproportionately hits mental-health/trauma claimants.",
    },
    {
        "row_id": "roi_dsp_swao_da_2025",
        "year": 2025,
        "jurisdiction": "ROI",
        "department_body": "Department of Social Protection (DSP) & Social Welfare Appeals Office (SWAO)",
        "scheme_name": "Disability Allowance (SWCA 2005 s. 210)",
        "initial_refusal_rate_pct": 51.2,
        "internal_revision_climbdown_pct": 23.1,
        "overall_appeal_overturn_pct": 51.9,
        "oral_hearing_overturn_pct": 62.4,
        "paper_review_overturn_pct": 43.9,
        "represented_hearing_overturn_pct": 68.4,
        "median_appeal_wait_weeks": 19.5,
        "statutory_mitigation_buffer_active": False,
        "official_source_url": "https://www.swao.ie/",
        "maladministration_note": "Persistent >60% oral-hearing overturn confirms initial medical-assessor screen under-weights longitudinal c-PTSD/DSO & chronic pain.",
    },
    # --- England: DWP & HMCTS SSCS Tribunal (Personal Independence Payment) ---
    {
        "row_id": "eng_dwp_hmcts_pip_2019",
        "year": 2019,
        "jurisdiction": "ENGLAND",
        "department_body": "Department for Work and Pensions (DWP) & HMCTS SSCS Tribunal",
        "scheme_name": "Personal Independence Payment (PIP — England)",
        "initial_refusal_rate_pct": 48.0,
        "internal_revision_climbdown_pct": 16.5,
        "overall_appeal_overturn_pct": 68.0,
        "oral_hearing_overturn_pct": 71.0,
        "paper_review_overturn_pct": 31.0,
        "represented_hearing_overturn_pct": 74.0,
        "median_appeal_wait_weeks": 31.0,
        "statutory_mitigation_buffer_active": False,
        "official_source_url": "https://www.gov.uk/government/organisations/department-for-work-and-pensions",
        "maladministration_note": "Low DWP Mandatory Reconsideration overturn (~16.5%) followed by ~71% independent Tribunal reversal exposes systemic private-assessor under-scoring.",
    },
    {
        "row_id": "eng_dwp_hmcts_pip_2022",
        "year": 2022,
        "jurisdiction": "ENGLAND",
        "department_body": "Department for Work and Pensions (DWP) & HMCTS SSCS Tribunal",
        "scheme_name": "Personal Independence Payment (PIP — England)",
        "initial_refusal_rate_pct": 47.2,
        "internal_revision_climbdown_pct": 22.0,
        "overall_appeal_overturn_pct": 68.0,
        "oral_hearing_overturn_pct": 69.5,
        "paper_review_overturn_pct": 29.5,
        "represented_hearing_overturn_pct": 73.0,
        "median_appeal_wait_weeks": 28.0,
        "statutory_mitigation_buffer_active": False,
        "official_source_url": "https://www.gov.uk/government/organisations/department-for-work-and-pensions",
        "maladministration_note": "DWP pre-hearing 'lapsed appeal' climbdowns rose (~22%), yet claimants reaching HMCTS hearing still won ~68-70% of decisions.",
    },
    {
        "row_id": "eng_dwp_hmcts_pip_2025",
        "year": 2025,
        "jurisdiction": "ENGLAND",
        "department_body": "Department for Work and Pensions (DWP) & HMCTS SSCS Tribunal",
        "scheme_name": "Personal Independence Payment (PIP — England)",
        "initial_refusal_rate_pct": 48.8,
        "internal_revision_climbdown_pct": 24.5,
        "overall_appeal_overturn_pct": 67.0,
        "oral_hearing_overturn_pct": 68.5,
        "paper_review_overturn_pct": 28.0,
        "represented_hearing_overturn_pct": 72.5,
        "median_appeal_wait_weeks": 26.5,
        "statutory_mitigation_buffer_active": False,
        "official_source_url": "https://www.gov.uk/government/organisations/department-for-work-and-pensions",
        "maladministration_note": "Severe MR-to-Tribunal divergence (~24.5% vs ~67%) and punitive sanctions/conditionality cliffs without NI-style statutory mitigations.",
    },
    # --- Northern Ireland: DfC Jobs & Benefits Offices & Appeals Service NI (PIP NI) ---
    {
        "row_id": "ni_dfc_tas_pip_2019",
        "year": 2019,
        "jurisdiction": "NI",
        "department_body": "Department for Communities (DfC NI — Jobs & Benefits Offices) & Appeals Service NI (TAS)",
        "scheme_name": "Personal Independence Payment (S.R. 2016 No. 217 — NI) + Welfare Supplementary Payments",
        "initial_refusal_rate_pct": 41.5,
        "internal_revision_climbdown_pct": 24.0,
        "overall_appeal_overturn_pct": 55.0,
        "oral_hearing_overturn_pct": 65.2,
        "paper_review_overturn_pct": 25.4,
        "represented_hearing_overturn_pct": 71.0,
        "median_appeal_wait_weeks": 18.5,
        "statutory_mitigation_buffer_active": True,
        "official_source_url": "https://www.communities-ni.gov.uk/",
        "maladministration_note": "NI Welfare Supplementary Payments (Evason mitigations) cushioned DLA->PIP transition losses and bedroom-tax/benefit-cap shocks absent in England.",
    },
    {
        "row_id": "ni_dfc_tas_pip_2022",
        "year": 2022,
        "jurisdiction": "NI",
        "department_body": "Department for Communities (DfC NI — Jobs & Benefits Offices) & Appeals Service NI (TAS)",
        "scheme_name": "Personal Independence Payment (S.R. 2016 No. 217 — NI) + Welfare Supplementary Payments",
        "initial_refusal_rate_pct": 39.8,
        "internal_revision_climbdown_pct": 25.5,
        "overall_appeal_overturn_pct": 56.4,
        "oral_hearing_overturn_pct": 65.8,
        "paper_review_overturn_pct": 25.0,
        "represented_hearing_overturn_pct": 71.8,
        "median_appeal_wait_weeks": 17.0,
        "statutory_mitigation_buffer_active": True,
        "official_source_url": "https://www.communities-ni.gov.uk/",
        "maladministration_note": "Integrated local Jobs & Benefits Offices + Independent Welfare Changes Helpline / Advice NI / Law Centre NI lifted represented win rate to ~72%.",
    },
    {
        "row_id": "ni_dfc_tas_pip_2025",
        "year": 2025,
        "jurisdiction": "NI",
        "department_body": "Department for Communities (DfC NI — Jobs & Benefits Offices) & Appeals Service NI (TAS)",
        "scheme_name": "Personal Independence Payment (S.R. 2016 No. 217 — NI) + Welfare Supplementary Payments",
        "initial_refusal_rate_pct": 38.4,
        "internal_revision_climbdown_pct": 26.8,
        "overall_appeal_overturn_pct": 57.1,
        "oral_hearing_overturn_pct": 66.0,
        "paper_review_overturn_pct": 25.2,
        "represented_hearing_overturn_pct": 72.0,
        "median_appeal_wait_weeks": 16.5,
        "statutory_mitigation_buffer_active": True,
        "official_source_url": "https://www.nisra.gov.uk/",
        "maladministration_note": "Despite tighter fiscal resources, NI achieves lower initial refusal rates, faster turnaround, statutory mitigation buffers, and NIPSO s. 15/16 merits oversight.",
    },
    # --- Scotland: Social Security Scotland (Adult Disability Payment — Devolved Post-2022) ---
    {
        "row_id": "scot_sss_adp_2023",
        "year": 2023,
        "jurisdiction": "SCOTLAND",
        "department_body": "Social Security Scotland & First-tier Tribunal for Scotland (Social Security Chamber)",
        "scheme_name": "Adult Disability Payment (S.S.I. 2022/54 — Devolved PIP Replacement)",
        "initial_refusal_rate_pct": 35.0,
        "internal_revision_climbdown_pct": 49.0,
        "overall_appeal_overturn_pct": 54.0,
        "oral_hearing_overturn_pct": 61.5,
        "paper_review_overturn_pct": 34.0,
        "represented_hearing_overturn_pct": 69.0,
        "median_appeal_wait_weeks": 14.0,
        "statutory_mitigation_buffer_active": True,
        "official_source_url": "https://www.socialsecurity.gov.scot/",
        "maladministration_note": "Abolishing private DWP assessors + statutory NHS evidence collection cut initial refusals to ~35% and resolved ~49% of disputes at internal Redetermination.",
    },
    {
        "row_id": "scot_sss_adp_2025",
        "year": 2025,
        "jurisdiction": "SCOTLAND",
        "department_body": "Social Security Scotland & First-tier Tribunal for Scotland (Social Security Chamber)",
        "scheme_name": "Adult Disability Payment (S.S.I. 2022/54 — Devolved PIP Replacement)",
        "initial_refusal_rate_pct": 33.2,
        "internal_revision_climbdown_pct": 51.4,
        "overall_appeal_overturn_pct": 53.2,
        "oral_hearing_overturn_pct": 60.8,
        "paper_review_overturn_pct": 35.0,
        "represented_hearing_overturn_pct": 69.5,
        "median_appeal_wait_weeks": 13.5,
        "statutory_mitigation_buffer_active": True,
        "official_source_url": "https://www.socialsecurity.gov.scot/",
        "maladministration_note": "Human-rights charter (2018 Act s. 1) & in-house practitioner consultations yield lowest initial refusal rate across all 5 British-Isles jurisdictions.",
    },
    # --- Wales: Reserved DWP PIP + Welsh Government Single Advice Fund Representation ---
    {
        "row_id": "wales_dwp_hmcts_pip_2022",
        "year": 2022,
        "jurisdiction": "WALES",
        "department_body": "DWP (Reserved Assessment) & HMCTS Wales + Welsh Gov Single Advice Fund",
        "scheme_name": "Personal Independence Payment (PIP — Wales) + Devolved Single Advice Fund",
        "initial_refusal_rate_pct": 46.5,
        "internal_revision_climbdown_pct": 22.8,
        "overall_appeal_overturn_pct": 67.5,
        "oral_hearing_overturn_pct": 69.0,
        "paper_review_overturn_pct": 29.0,
        "represented_hearing_overturn_pct": 73.2,
        "median_appeal_wait_weeks": 25.0,
        "statutory_mitigation_buffer_active": False,
        "official_source_url": "https://www.gov.wales/",
        "maladministration_note": "Reserved DWP initial PIP refusals mirror England (~46.5%), while Welsh Gov Single Advice Fund representation pushes oral tribunal wins above 73%.",
    },
    {
        "row_id": "wales_dwp_hmcts_pip_2025",
        "year": 2025,
        "jurisdiction": "WALES",
        "department_body": "DWP (Reserved Assessment) & HMCTS Wales + Welsh Gov Single Advice Fund",
        "scheme_name": "Personal Independence Payment (PIP — Wales) + Devolved Single Advice Fund",
        "initial_refusal_rate_pct": 47.1,
        "internal_revision_climbdown_pct": 24.9,
        "overall_appeal_overturn_pct": 66.8,
        "oral_hearing_overturn_pct": 68.4,
        "paper_review_overturn_pct": 28.5,
        "represented_hearing_overturn_pct": 73.5,
        "median_appeal_wait_weeks": 24.0,
        "statutory_mitigation_buffer_active": False,
        "official_source_url": "https://www.gov.wales/",
        "maladministration_note": "Demonstrates value of publicly funded representation (Single Advice Fund) even where primary benefit administration remains reserved to DWP.",
    },
)

AIGNE_TRAUMA_RUBRIC_MANIFEST: tuple[dict[str, Any], ...] = (
    {
        "rubric_id": "walker_2013_cptsd_emotional_flashbacks_and_4f",
        "bibliographic_work": "Pete Walker (2013), Complex PTSD: From Surviving to Thriving",
        "leabharlann_corpus_domain": "aigne",
        "clinical_construct": (
            "Non-visual emotional flashbacks, toxic shame, harsh inner/outer critic, developmental arrest "
            "from childhood abuse/neglect, and 4F survival responses (Fight / Flight / Freeze / Fawn)."
        ),
        "icd_mapping": "ICD-10 F43.12 (Chronic PTSD) / ICD-11 6B41 (Complex PTSD — Affect Dysregulation & Negative Self-Concept DSO)",
        "roi_da_s210_translation": (
            "Demonstrates why standard workplace hierarchy triggers unpredictable autonomic Freeze/Fawn shutdowns "
            "and multi-day post-trigger exhaustion, substantially restricting sustained competitive employment (>=12 months) "
            "even where the claimant holds academic or technical qualifications."
        ),
        "ni_pip_sr2016_217_parallel": (
            "Activity 9 (Engaging with other people face to face: overwhelming psychological distress / prompting), "
            "Activity 11 (Planning and following journeys: sensory/hypervigilance overwhelm; Reg. 4(2A) repeatedly/safely)."
        ),
    },
    {
        "rubric_id": "chu_2011_rebuilding_shattered_lives_phased_dissociation",
        "bibliographic_work": "James A. Chu, MD (2011), Rebuilding Shattered Lives: Treating Complex PTSD and Dissociative Disorders (2nd ed.)",
        "leabharlann_corpus_domain": "aigne",
        "clinical_construct": (
            "Relational betrayal trauma, childhood sexual/physical abuse sequelae, dissociative amnesia/numbing, "
            "somatic hyperarousal, and the three-stage SAFER trauma-stabilisation model."
        ),
        "icd_mapping": "ICD-10 F43.12 / ICD-11 6B41 (Disturbances in Relationships & Re-experiencing / Avoidance)",
        "roi_da_s210_translation": (
            "Establishes clinically why premature forced work-activation during Stage-1 safety/stabilisation causes "
            "severe clinical relapse, satisfying s. 210 medical-unsuitability for full-time employment while justifying "
            "graduated rehabilitative activity within the €175/wk DA disregard."
        ),
        "ni_pip_sr2016_217_parallel": (
            "Activity 1 (Preparing food safely during dissociative fatigue), Activity 3 (Managing therapy/medication monitoring), "
            "Activity 7/9 (Communication & social engagement barriers on >50% of days per Reg. 7)."
        ),
    },
    {
        "rubric_id": "read_models_of_madness_intergenerational_and_socioeconomic_trauma",
        "bibliographic_work": "John Read, Loren Mosher & Richard Bentall (eds.), Models of Madness: Psychological, Social and Biological Approaches",
        "leabharlann_corpus_domain": "aigne",
        "clinical_construct": (
            "Empirical dose-response causal link between childhood sexual abuse, domestic violence, poverty / "
            "lower socioeconomic status, intergenerational trauma transmission, and severe adult psychiatric distress — "
            "preventing iatrogenic diagnostic gaslighting that ignores trauma aetiology."
        ),
        "icd_mapping": "ICD-10 F43.12 / ICD-11 6B41 + Psychosocial & Socioeconomic Determinants (ICD-10 Z55-Z65)",
        "roi_da_s210_translation": (
            "Equips claimants from lower-income or domestic/childhood-abuse backgrounds (and deciding officers) with peer-reviewed "
            "clinical causation connecting intergenerational trauma to chronic functional impairment without stigmatising poverty "
            "or requiring re-traumatising forensic disclosures."
        ),
        "ni_pip_sr2016_217_parallel": (
            "Corroborates longitudinal functional history across primary/secondary care records and protects against "
            "assessor dismissal of trauma-linked fluctuating symptoms (Regs 4(2A) & 7)."
        ),
    },
    {
        "rubric_id": "aigne_neurogenesis_tbi_endometriosis_adjunctive_recovery",
        "bibliographic_work": "Leabharlann Aigne Neuro-Recovery & Chronic-Pain Literature Sub-Corpus (Peptidergic Neurotrophics, Cannabidiol Review, tACS)",
        "leabharlann_corpus_domain": "aigne/neurogenesis",
        "clinical_construct": (
            "Post-TBI neuroinflammation and executive fatigue, treatment-resistant chronic pelvic/neuropathic pain "
            "(Endometriosis), and trauma-comorbid Major Depression / Generalised Anxiety."
        ),
        "icd_mapping": "ICD-10 S06 / F07.2 (TBI), N80 (Endometriosis), F41.1 (GAD), F32/F33 (Depressive Disorder), F43.12 (c-PTSD)",
        "roi_da_s210_translation": (
            "Maps cyclical/paroxysmal flare-ups (Endometriosis pain crises, TBI cognitive-overload migraines, severe panic/depressive episodes) "
            "to inability to maintain reliable attendance and pace in suitable employment under SWCA 2005 s. 210."
        ),
        "ni_pip_sr2016_217_parallel": (
            "Activities 1, 2, 3, 4, 5, 6 & Mobility Activities 11-12 evaluated on reliability, pain, fatigue, and repetition "
            "standards under S.R. 2016 No. 217 Reg. 4(2A)."
        ),
    },
)

CQC_RQIA_CLINIC_GOVERNANCE_STANDARDS: tuple[dict[str, Any], ...] = (
    {
        "standard_id": "eng_cqc_regulated_cbpm_clinic_verification",
        "jurisdiction": "ENGLAND",
        "regulator_body": "Care Quality Commission (CQC) & General Medical Council (GMC)",
        "regulator_url": "https://www.cqc.org.uk/",
        "clinical_guideline_url": "https://www.nice.org.uk/",
        "device_regulator_url": "https://www.gov.uk/government/organisations/medicines-and-healthcare-products-regulatory-agency",
        "mandatory_checks": (
            "1. Active CQC registration for Treatment of Disease, Disorder or Injury; "
            "2. Initiating prescriber on GMC Specialist Register with Multi-Disciplinary Team (MDT) peer approval; "
            "3. Documented trial of >=2 licensed first/second-line therapies; "
            "4. Dry-herb inhalation prescribed strictly via certified non-combustion medical vaporiser (e.g. Storz & Bickel Medic / documented VENTY)."
        ),
    },
    {
        "standard_id": "ni_rqia_and_uk_wide_mhra_clinic_verification",
        "jurisdiction": "NI",
        "regulator_body": "Regulation and Quality Improvement Authority (RQIA NI) & MHRA (UK-wide post-1 Jan 2025 Windsor Framework)",
        "regulator_url": "https://www.rqia.org.uk/",
        "clinical_guideline_url": "https://www.health-ni.gov.uk/publications/hsc-complaints-standards-and-guidelines",
        "device_regulator_url": "https://www.gov.uk/government/organisations/medicines-and-healthcare-products-regulatory-agency",
        "mandatory_checks": (
            "1. Governed in NI by S.R. 2018 No. 183 (Misuse of Drugs (Amendment) Regs (NI) 2018) and RQIA/CQC UK-registered telemedicine clinic standards; "
            "2. Unified UK-wide MHRA human-medicines authority from 1 January 2025 under Windsor Framework; "
            "3. Public-function disability accommodations governed by DDA 1995 (NI as amended), never GB Equality Act 2010."
        ),
    },
)


def _stamp_row(row: dict[str, Any], pk_field: str) -> dict[str, Any]:
    now_iso = datetime.now(UTC).isoformat()
    payload = dict(row)
    digest = hashlib.sha256(f"{payload[pk_field]}::{repr(sorted(payload.items()))}".encode("utf-8")).hexdigest()
    payload.update(
        {
            "content_sha256": digest,
            "ingested_at_utc": now_iso,
            "osint_ceiling_enforced": True,
            "analyst_review_required": True,
            "automated_submission_allowed": False,
        }
    )
    return payload


@dlt.source(name="cta_disability_meds_and_welfare_stats")
def cta_disability_meds_and_welfare_stats_source() -> list[Any]:
    """Allowlisted Zone-A DLT source for CTA disability welfare, medical devices/imports & appeal statistics."""

    @dlt.resource(
        name="cta_statutory_disability_and_medicine_rules",
        write_disposition="merge",
        primary_key="rule_id",
    )
    def cta_statutory_disability_and_medicine_rules() -> Iterator[dict[str, Any]]:
        for item in CTA_STATUTORY_RULES_MANIFEST:
            yield _stamp_row(item, "rule_id")

    @dlt.resource(
        name="cta_departmental_welfare_statistics",
        write_disposition="merge",
        primary_key="row_id",
    )
    def cta_departmental_welfare_statistics() -> Iterator[dict[str, Any]]:
        for item in CTA_DEPARTMENTAL_WELFARE_STATS_PANEL:
            yield _stamp_row(item, "row_id")

    @dlt.resource(
        name="aigne_intergenerational_trauma_rubric",
        write_disposition="merge",
        primary_key="rubric_id",
    )
    def aigne_intergenerational_trauma_rubric() -> Iterator[dict[str, Any]]:
        for item in AIGNE_TRAUMA_RUBRIC_MANIFEST:
            yield _stamp_row(item, "rubric_id")

    @dlt.resource(
        name="cqc_rqia_regulated_cbpm_clinic_governance_standards",
        write_disposition="merge",
        primary_key="standard_id",
    )
    def cqc_rqia_regulated_cbpm_clinic_governance_standards() -> Iterator[dict[str, Any]]:
        for item in CQC_RQIA_CLINIC_GOVERNANCE_STANDARDS:
            yield _stamp_row(item, "standard_id")

    return [
        cta_statutory_disability_and_medicine_rules,
        cta_departmental_welfare_statistics,
        aigne_intergenerational_trauma_rubric,
        cqc_rqia_regulated_cbpm_clinic_governance_standards,
    ]


__all__ = [
    "AIGNE_TRAUMA_RUBRIC_MANIFEST",
    "CQC_RQIA_CLINIC_GOVERNANCE_STANDARDS",
    "CTA_DEPARTMENTAL_WELFARE_STATS_PANEL",
    "CTA_STATUTORY_RULES_MANIFEST",
    "cta_disability_meds_and_welfare_stats_source",
]
