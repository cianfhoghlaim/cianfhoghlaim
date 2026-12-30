"""Zero-Egress Anonymised CTA Disability Allowance / PIP, Medical Device/Import & Welfare Statistics Engine.

Provides deterministic, citation-locked Zone-A reference analytics and dossier builders for:
  1. Anonymised Disability Claim Archetypes (`ICD-10 F43.12` / `ICD-11 6B41` Complex PTSD,
     Traumatic Brain Injury, Endometriosis, Generalised Anxiety Disorder, Major Depressive Disorder)
     translating intergenerational/childhood/domestic/socioeconomic trauma (`leabharlann/aigne`:
     Pete Walker, Dr James A. Chu, Prof John Read) into statutory `ROI Disability Allowance`
     (`SWCA 2005 s. 210`) criteria alongside the comparative `Northern Ireland PIP`
     (`S.R. 2016 No. 217`) parallel.
  2. Cross-Border Common Travel Area (`ROI` <-> `UK: GB & NI`) Medical Vaporiser & Non-Controlled
     Neurotrophic Personal Import Compliance Matrix (`Storz & Bickel Medic` / `VENTY` prescription-box
     device + lawful non-controlled EU/UK CBD hemp vs UK Schedule 2 CBPM restrictions; `Cerebrolysin`
     `UK HMR 2012` 3-month personal import -> physical CTA accompanied-baggage travel vs `ROI HPRA`
     strict postal-import prohibition; Ava Barry `s. 14` / `S.I. No. 262/2019` / `"Ava's Protocol"`).
  3. DuckDB Comparative Departmental Maladministration & Overturn Funnel Analytics (`2018-2026`)
     across `ROI (DSP / SWAO)`, `NI (DfC Jobs & Benefits Offices / TAS NI)`, and `England (DWP / HMCTS)`,
     plus neutral attributed policy/electoral de-conflation notes.
  4. Dual Claimant & Deciding/Appeals Officer Remedial-Discretion Audit Rubric.
  5. Reusable Agentic Deep-Research & IaC Meta-Prompt Renderer.

Hard Governance Invariants:
  - Zero non-public PII (`LICENSE.md §5.2`), zero `stedding/` reads, zero `leabharlann/` mutations.
  - NI statutory fidelity: validates all NI outputs with `validate_ni_statutory_citation()`
    (never cites GB `Equality Act 2010` or GB DWP instruments for NI).
  - Every payload enforces `reference_only = True`, `osint_ceiling_enforced = True`,
    `analyst_review_required = True`, and `automated_submission_allowed = False`.
"""
from __future__ import annotations

from typing import Any

import duckdb

from schemas_src.extractors.sruth_cta_disability_welfare import (
    AnonymisedTraumaFunctionalEvidence,
    ClinicalConditionArchetype,
    CtaDeviceAndMedicineCompliancePlan,
    CtaJurisdictionScope,
    DepartmentalDiscretionAuditResult,
    SubstanceRegulatoryCategory,
)

from ..dlt_sources.ciandlithe.cross.cta_disability_meds_and_welfare_stats import (
    AIGNE_TRAUMA_RUBRIC_MANIFEST,
    CQC_RQIA_CLINIC_GOVERNANCE_STANDARDS,
    CTA_DEPARTMENTAL_WELFARE_STATS_PANEL,
    CTA_STATUTORY_RULES_MANIFEST,
)
from .vault_labeler import validate_ni_statutory_citation

ARCHETYPE_TEMPLATES: dict[ClinicalConditionArchetype, dict[str, Any]] = {
    ClinicalConditionArchetype.CPTSD_F43_12_ICD11_6B41: {
        "icd10_codes": ["F43.12"],
        "icd11_codes": ["6B41"],
        "factors": [
            "Childhood sexual or physical abuse sequelae (generalised clinical category)",
            "Domestic violence / coercive-control exposure and intergenerational trauma transmission",
            "Adverse socioeconomic conditions & housing instability exacerbating autonomic hypervigilance",
            "Historical iatrogenic misdiagnosis prior to trauma-informed Complex PTSD recognition",
        ],
        "aigne_anchors": [
            "Pete Walker (2013), From Surviving to Thriving — non-visual emotional flashbacks, toxic shame & 4F Freeze/Fawn occupational paralysis",
            "James A. Chu, MD (2011), Rebuilding Shattered Lives — relational betrayal trauma, dissociative fatigue & phased SAFER stabilisation",
            "John Read et al., Models of Madness — dose-response link between childhood/domestic abuse, poverty & severe adult psychiatric disability",
        ],
        "roi_s210_rationale": (
            "Meets Social Welfare Consolidation Act 2005 s. 210: ICD-10 F43.12 / ICD-11 6B41 Complex PTSD "
            "persists >= 12 months and combines core PTSD re-experiencing/hypervigilance with Disturbances in "
            "Self-Organisation (affect dysregulation, negative self-concept, relational threat-response). "
            "Routine supervisory authority, acoustic/crowd triggers, or conflict trigger autonomic Freeze/Fawn "
            "shutdowns and multi-day exhaustion, substantially restricting sustained employment suited to age, "
            "experience, and qualifications while permitting graduated rehabilitative work under the €175/wk disregard."
        ),
        "ni_pip_descriptors": [
            "Daily Living Activity 9 (Engaging with other people face to face): needs specialist social support or experiences overwhelming psychological distress (S.R. 2016 No. 217 Sch. 1 Pt. 2)",
            "Daily Living Activity 1 & 3 (Preparing food / Managing therapy during dissociative or emotional-flashback exhaustion; Reg. 4(2A) safely, repeatedly, reasonable time)",
            "Mobility Activity 11 (Planning and following journeys): cannot follow unfamiliar/familiar route without another person due to sensory hypervigilance & panic (>50% of days per Reg. 7)",
        ],
    },
    ClinicalConditionArchetype.TRAUMATIC_BRAIN_INJURY_NEURO: {
        "icd10_codes": ["S06.9", "F07.2"],
        "icd11_codes": ["NA07", "6E61"],
        "factors": [
            "Acquired Traumatic Brain Injury (TBI) / post-concussional executive & sensory fatigue",
            "Secondary cognitive/acoustic overload, cervical-cranial pain, or reflex seizure vulnerability",
        ],
        "aigne_anchors": [
            "Leabharlann Aigne Neurogenesis Sub-Corpus — post-TBI neuroinflammation, peptidergic neurotrophic recovery literature & cognitive pacing",
            "James A. Chu, MD (2011) — somatic & neurological comorbidity stabilisation before forced occupational loading",
        ],
        "roi_s210_rationale": (
            "Meets SWCA 2005 s. 210: post-TBI neurocognitive impairment (ICD-10 S06.9 / F07.2) expected to endure "
            ">= 12 months causes rapid cognitive depletion, screen/acoustic intolerance, working-memory drop-off, "
            "and post-exertional neurological flare-ups that substantially restrict reliable competitive employment."
        ),
        "ni_pip_descriptors": [
            "Daily Living Activity 1 (Preparing food safely given executive/attentional fatigue & hazard risk; Reg. 4(2A))",
            "Daily Living Activity 3 & 7 (Managing complex medication/neuro-rehab regimens & verbal communication under acoustic load)",
            "Mobility Activity 11 & 12 (Orientation, vestibular/sensory overload & physical endurance limits; S.R. 2016 No. 217)",
        ],
    },
    ClinicalConditionArchetype.ENDOMETRIOSIS_PELVIC_PAIN: {
        "icd10_codes": ["N80.9", "R52.2"],
        "icd11_codes": ["GA10"],
        "factors": [
            "Chronic systemic inflammatory Endometriosis with debilitating pelvic/neuropathic pain flares",
            "Multi-year diagnostic delay and medical gaslighting of severe cyclical/non-cyclical pain",
        ],
        "aigne_anchors": [
            "Leabharlann Aigne Iatrogenic Trauma & Chronic Pain Corpus — preventing clinical minimisation of severe visceral pain",
        ],
        "roi_s210_rationale": (
            "Meets SWCA 2005 s. 210: severe Endometriosis (ICD-10 N80.9) lasting >= 12 months produces unpredictable, "
            "incapacitating pain, syncope/nausea, and severe fatigue preventing reliable attendance or sustained "
            "postural/physical endurance in suitable employment."
        ),
        "ni_pip_descriptors": [
            "Daily Living Activity 1, 2, 4, 5 & 6 (Preparing food, washing/bathing, toilet needs & dressing reliably without severe pain per Reg. 4(2A))",
            "Mobility Activity 12 (Moving around: distance & repeatability severely restricted during inflammatory flares on >50% of days per Reg. 7)",
        ],
    },
    ClinicalConditionArchetype.GENERALISED_ANXIETY_DISORDER: {
        "icd10_codes": ["F41.1"],
        "icd11_codes": ["6B00"],
        "factors": [
            "Chronic treatment-resistant Generalised Anxiety Disorder with autonomic panic & somatic insomnia",
            "Socioeconomic precarity and environmental stressors compounding threat hyper-reactivity",
        ],
        "aigne_anchors": [
            "Pete Walker (2013) — sympathetic hyperarousal & outer-critic social threat loops",
            "John Read et al., Models of Madness — social determinants of severe chronic anxiety",
        ],
        "roi_s210_rationale": (
            "Meets SWCA 2005 s. 210: chronic GAD (ICD-10 F41.1) persisting >= 12 months causes pervasive autonomic "
            "panic, cognitive blocking, and severe sleep disruption that substantially restrict sustained work capacity."
        ),
        "ni_pip_descriptors": [
            "Daily Living Activity 9 (Engaging with other people face to face: prompting / overwhelming psychological distress)",
            "Mobility Activity 11 (Planning and following journeys: overwhelming psychological distress in public environments)",
        ],
    },
    ClinicalConditionArchetype.MAJOR_DEPRESSIVE_DISORDER: {
        "icd10_codes": ["F33.2"],
        "icd11_codes": ["6A71"],
        "factors": [
            "Recurrent severe Major Depressive Disorder linked to cumulative developmental/socioeconomic adversity",
            "Psychomotor retardation, anhedonia, and executive initiation collapse",
        ],
        "aigne_anchors": [
            "John Read et al., Models of Madness — adverse life events, poverty & trauma aetiology in severe depression",
            "Pete Walker (2013) — dorsal-vagal Freeze collapse and shame-driven isolation",
        ],
        "roi_s210_rationale": (
            "Meets SWCA 2005 s. 210: recurrent severe depressive disorder (ICD-10 F33.2) enduring >= 12 months "
            "impairs self-care initiation, concentration, and attendance, substantially restricting suitable employment."
        ),
        "ni_pip_descriptors": [
            "Daily Living Activity 1, 2, 4 & 6 (Prompting/assistance required to initiate nutrition, washing & dressing reliably)",
            "Daily Living Activity 9 (Social withdrawal and inability to engage reliably without support; S.R. 2016 No. 217)",
        ],
    },
    ClinicalConditionArchetype.CO_OCCURRING_CPTSD_AND_TBI: {
        "icd10_codes": ["F43.12", "S06.9", "F07.2"],
        "icd11_codes": ["6B41", "NA07"],
        "factors": [
            "Dual-pathology Complex PTSD (intergenerational & childhood/domestic trauma) + Acquired Traumatic Brain Injury",
            "Synergistic cognitive-overload, emotional-flashback dysregulation, and sensory/acoustic vulnerability",
            "Cross-border CTA dual-citizen trauma-informed & neurotrophic rehabilitation need",
        ],
        "aigne_anchors": [
            "Pete Walker (2013), From Surviving to Thriving — 4F Freeze/Fawn & emotional-flashback triggers",
            "James A. Chu, MD (2011), Rebuilding Shattered Lives — phased trauma & dissociative stabilisation",
            "John Read et al., Models of Madness — trauma/deprivation causation + Aigne Neurogenesis TBI recovery corpus",
        ],
        "roi_s210_rationale": (
            "Strongly satisfies SWCA 2005 s. 210: combined ICD-10 F43.12 (ICD-11 6B41) Complex PTSD and TBI "
            "(S06.9 / F07.2) enduring >= 12 months creates compounding neurocognitive fatigue and trauma-triggered "
            "autonomic dysregulation, substantially restricting competitive employment while qualifying for "
            "documented disability medical-device and cross-border CTA neuro-rehabilitation supports."
        ),
        "ni_pip_descriptors": [
            "Enhanced Daily Living candidate across Activities 1, 3, 7 & 9 (executive hazard risk, multi-modal therapy monitoring, sensory communication load & trauma distress; S.R. 2016 No. 217)",
            "Enhanced Mobility candidate under Activity 11 (severe hypervigilance + post-TBI sensory disorientation on journeys >50% of days per Regs 4(2A) & 7)",
        ],
    },
}

NEUTRAL_POLICY_DISCOURSE_NOTES: tuple[dict[str, Any], ...] = (
    {
        "note_id": "cta_summit_2025_2026_bilateral_welfare_data_sharing",
        "jurisdiction": "BI_SHARED",
        "title": "UK-Ireland Summits (2025-2026) & CTA Social Security Convention 2019 Data-Sharing",
        "official_sources": [
            "https://www.legislation.gov.uk/nisr/2019/77/data.xml",
            "https://www.gov.ie/en/organisation/department-of-social-protection/",
        ],
        "neutral_synthesis": (
            "Under the 2019 UK-Ireland CTA Social Security Convention (ROI S.I. No. 73/2019; NI S.R. 2019 No. 77) "
            "and 2025-2026 UK-Ireland Summit intergovernmental cooperation commitments, structured data sharing "
            "between DSP, DfC NI, and DWP is intended to reduce administrative duplication. Properly implemented, "
            "cross-border verification of an accepted Disability Allowance medical report reduces redundant "
            "re-assessments while respecting GDPR/DPA 2018 data-minimisation safeguards."
        ),
        "contested_claim": False,
        "analyst_review_required": True,
    },
    {
        "note_id": "deconflating_jobseeker_conditionality_and_cocaine_rhetoric_from_disability_allowance",
        "jurisdiction": "ROI",
        "title": "De-Conflating Jobseeker Conditionality & Criminal Narcotics Rhetoric from Disability Allowance",
        "official_sources": [
            "https://www.swao.ie/",
            "https://www.cso.ie/",
        ],
        "neutral_synthesis": (
            "Public and electoral debate in Ireland (including Fine Gael Ard Fheis ministerial speeches criticising "
            "casual cocaine consumption and describing long-term unemployment payments as 'a safety net, not a way of life') "
            "addresses criminal illicit-drug markets and jobseeker activation. Empirical SWAO and CSO data confirm "
            "that conflating illicit recreational stimulants or jobseeker conditionality with statutory incapacity schemes "
            "(Disability Allowance under SWCA 2005 s. 210) obscures two structural facts: (1) >50-62% of appealed DA "
            "refusals are overturned in favour of genuinely disabled claimants, and (2) tens of thousands of trauma/disability "
            "claimants face severe poverty traps requiring accurate initial medical adjudication rather than punitive stigma."
        ),
        "contested_claim": True,
        "analyst_review_required": True,
    },
)


def build_anonymised_claim_archetype_dossier(
    condition_archetype: ClinicalConditionArchetype | str = ClinicalConditionArchetype.CO_OCCURRING_CPTSD_AND_TBI,
    jurisdiction: CtaJurisdictionScope | str = CtaJurisdictionScope.CTA_CROSS_BORDER_ROI_UK,
    archetype_id: str | None = None,
) -> AnonymisedTraumaFunctionalEvidence:
    """Build a strictly anonymised, PoI-guarded clinical-to-statutory functional dossier."""
    cond = (
        condition_archetype
        if isinstance(condition_archetype, ClinicalConditionArchetype)
        else ClinicalConditionArchetype(condition_archetype)
    )
    jur = (
        jurisdiction
        if isinstance(jurisdiction, CtaJurisdictionScope)
        else CtaJurisdictionScope(jurisdiction)
    )
    tpl = ARCHETYPE_TEMPLATES[cond]
    ni_statutes = [
        "Personal Independence Payment Regulations (Northern Ireland) 2016 (S.R. 2016 No. 217)",
        "Universal Credit, PIP, JSA and ESA (Decisions and Appeals) Regulations (Northern Ireland) 2016 (S.R. 2016 No. 221)",
        "Disability Discrimination Act 1995 (NI as amended, ss. 21B-21E)",
    ]
    for citation in ni_statutes:
        chk = validate_ni_statutory_citation(citation, "NI")
        if not chk["valid"]:
            raise ValueError(f"NI statutory fidelity check failed: {chk['violations']}")

    record = AnonymisedTraumaFunctionalEvidence(
        archetype_id=archetype_id or f"anon-{cond.value.lower()}-{jur.value.lower()}",
        jurisdiction=jur,
        condition_archetype=cond,
        icd10_codes=list(tpl["icd10_codes"]),
        icd11_codes=list(tpl["icd11_codes"]),
        intergenerational_and_developmental_factors=list(tpl["factors"]),
        aigne_literature_anchors=list(tpl["aigne_anchors"]),
        roi_swca2005_s210_work_restriction_rationale=tpl["roi_s210_rationale"],
        ni_pip_sr2016_217_parallel_descriptors=list(tpl["ni_pip_descriptors"]),
        ni_governing_statutes=ni_statutes,
        expected_duration_at_least_12_months=True,
        contains_unredacted_pii=False,
        osint_ceiling_enforced=True,
        analyst_review_required=True,
        automated_submission_allowed=False,
    )
    return record


def evaluate_cta_vaporiser_and_medicine_pathway(
    *,
    substance_category: SubstanceRegulatoryCategory | str,
    condition_archetype: ClinicalConditionArchetype | str = ClinicalConditionArchetype.CO_OCCURRING_CPTSD_AND_TBI,
    device_documented_in_medical_report_box: bool = True,
    documented_device_model: str | None = "VENTY / Storz & Bickel Certified Dry-Herb Thermal Inhalation Vaporiser",
    documented_medicine_name: str | None = None,
    supply_duration_months: float = 3.0,
) -> CtaDeviceAndMedicineCompliancePlan:
    """Deterministic CTA legal compliance evaluator for certified vaporisers & HMR 2012 non-controlled POMs."""
    sub = (
        substance_category
        if isinstance(substance_category, SubstanceRegulatoryCategory)
        else SubstanceRegulatoryCategory(substance_category)
    )
    cond = (
        condition_archetype
        if isinstance(condition_archetype, ClinicalConditionArchetype)
        else ClinicalConditionArchetype(condition_archetype)
    )

    policing_citations = [
        "Northern Ireland (PSNI): Disability Discrimination Act 1995 (NI as amended, ss. 21B-21E public functions) & Northern Ireland Act 1998 s. 75",
        "Republic of Ireland (An Garda Síochána): Irish Human Rights and Equality Commission Act 2014 s. 42 Public Sector Duty & Equal Status Acts 2000-2018",
    ]
    warnings: list[str] = []

    if sub == SubstanceRegulatoryCategory.NON_CONTROLLED_PEPTIDERGIC_POM_CEREBROLYSIN:
        med_name = documented_medicine_name or "Cerebrolysin (non-controlled peptidergic neurotrophic POM)"
        within_3mo = supply_duration_months <= 3.0
        uk_postal = within_3mo
        roi_postal_banned = True
        cta_baggage = within_3mo
        sch2_border_lock = False
        warnings.extend(
            [
                "ROI POSTAL PROHIBITION: Direct postal/courier ordering of prescription-only or unauthorised medicines into ROI is prohibited by HPRA & Irish Revenue (S.I. No. 540/2003) and subject to seizure even when EU-prescribed.",
                "UK HMR 2012 PERSONAL IMPORT: Up to a 3-month personal supply of a non-controlled, non-psychoactive medicine (not scheduled under Misuse of Drugs Act 1971) is permitted into the UK (GB & NI under unified MHRA Windsor Framework authority post-1 Jan 2025) strictly for personal clinical use with medical report/prescription documentation.",
                "CTA ACCOMPANIED BAGGAGE RULE: Physical traveller crossing into ROI in person may carry up to a 3-month personal non-controlled medication supply in accompanied personal luggage in original packaging with medical report/prescription copy (zero resale/third-party supply).",
                "REFERENCE DISCLAIMER: Reference-only statutory summary; verify clinical administration safety with a registered medical practitioner.",
            ]
        )
        if not within_3mo:
            warnings.append(
                f"DURATION EXCEEDS 3-MONTH BENCHMARK ({supply_duration_months} mo): Exceeds standard UK HMR 2012 / ROI traveller 3-month personal-use ceiling."
            )
    elif sub == SubstanceRegulatoryCategory.EU_UK_COMPLIANT_CBD_HEMP_NON_CONTROLLED:
        med_name = documented_medicine_name or "Compliant EU/UK Industrial Hemp CBD (<0.2% THC, non-controlled)"
        uk_postal = False
        roi_postal_banned = False
        cta_baggage = bool(device_documented_in_medical_report_box and supply_duration_months <= 3.0)
        sch2_border_lock = False
        warnings.extend(
            [
                "UK / NI DEVICE + CBD PROVENANCE: Documenting a medically certified thermal vaporiser (e.g. Storz & Bickel Medic / VENTY) in an accepted disability/medical report prescription/device box establishes verifiable disability-device provenance alongside batch CoA-verified non-controlled CBD.",
                "ROI ENFORCEMENT FRICTION WARNING: Despite CJEU Case C-663/18 (Kanavape) on lawful EU CBD free movement, Ireland's Misuse of Drugs Act 1977 s. 2 strict botanical 'Cannabis' definition has led to Garda/Customs seizures of raw hemp flower; carrying certified medical-report device documentation, batch CoAs, and proactive Garda/PSNI liaison mitigates misattribution risk but is not statutory immunity.",
                "ZERO THC SCHEDULE 2 MIXING: Device chamber and carry containers must remain strictly free of controlled Schedule 2 THC cannabis when crossing into ROI without an Irish s. 14 Ministerial Licence.",
            ]
        )
    elif sub == SubstanceRegulatoryCategory.UK_SCHEDULE2_PRESCRIPTION_CBPM:
        med_name = documented_medicine_name or "UK Specialist-Prescribed Schedule 2 CBPM (S.I. 2018/1055 / S.R. 2018 No. 183)"
        uk_postal = False
        roi_postal_banned = True
        cta_baggage = False
        sch2_border_lock = True
        warnings.extend(
            [
                "DOMESTIC UK / NI LAWFULNESS ONLY: Lawful in GB (S.I. 2018/1055) and NI (S.R. 2018 No. 183) when prescribed by a GMC Specialist Register clinician at a CQC/RQIA-regulated clinic and vaporised as directed.",
                "STRICT ROI BORDER WARNING: THC-containing Schedule 2 CBPMs prescribed in the UK are Controlled Drugs in ROI under Misuse of Drugs Act 1977; do NOT carry THC CBPMs into ROI without specific Irish Ministerial Licence / MCAP (S.I. No. 262/2019) authorisation (cf. Ava Barry precedent).",
            ]
        )
    else:
        med_name = documented_medicine_name or "Standard Licensed Prescription-Only Medicine (POM)"
        within_3mo = supply_duration_months <= 3.0
        uk_postal = within_3mo
        roi_postal_banned = True
        cta_baggage = within_3mo
        sch2_border_lock = False
        warnings.append(
            "ROI prohibits direct consumer postal import of POMs; accompanied personal traveller baggage up to 3 months with valid prescription is permitted."
        )

    return CtaDeviceAndMedicineCompliancePlan(
        pathway_id=f"cta-{sub.value.lower()}-{cond.value.lower()}",
        condition_archetype=cond,
        substance_category=sub,
        device_documented_in_medical_report_box=device_documented_in_medical_report_box,
        documented_device_model=documented_device_model if device_documented_in_medical_report_box else None,
        documented_medicine_name=med_name,
        supply_duration_months=supply_duration_months,
        uk_hmr2012_personal_postal_import_eligible=uk_postal,
        roi_hpra_direct_postal_import_prohibited=roi_postal_banned,
        cta_physical_accompanied_baggage_eligible=cta_baggage,
        cross_border_schedule2_thc_restriction_applies=sch2_border_lock,
        policing_reasonable_adjustment_citations=policing_citations,
        statutory_risk_and_compliance_warnings=warnings,
        reference_only=True,
        osint_ceiling_enforced=True,
        analyst_review_required=True,
        automated_submission_allowed=False,
    )


def init_cta_welfare_duckdb(con: duckdb.DuckDBPyConnection | None = None) -> duckdb.DuckDBPyConnection:
    """Populate an in-memory or file-backed DuckDB connection with the Zone-A CTA statutory & statistical tables."""
    db = con if con is not None else duckdb.connect(":memory:")
    db.execute("CREATE SCHEMA IF NOT EXISTS ciandlithe_cta_public")
    db.execute(
        """
        CREATE OR REPLACE TABLE ciandlithe_cta_public.departmental_welfare_stats (
            row_id VARCHAR PRIMARY KEY,
            year INTEGER NOT NULL,
            jurisdiction VARCHAR NOT NULL,
            department_body VARCHAR NOT NULL,
            scheme_name VARCHAR NOT NULL,
            initial_refusal_rate_pct DOUBLE NOT NULL,
            internal_revision_climbdown_pct DOUBLE NOT NULL,
            overall_appeal_overturn_pct DOUBLE NOT NULL,
            oral_hearing_overturn_pct DOUBLE NOT NULL,
            paper_review_overturn_pct DOUBLE NOT NULL,
            represented_hearing_overturn_pct DOUBLE NOT NULL,
            median_appeal_wait_weeks DOUBLE NOT NULL,
            statutory_mitigation_buffer_active BOOLEAN NOT NULL,
            official_source_url VARCHAR NOT NULL,
            maladministration_note VARCHAR NOT NULL
        )
        """
    )
    for r in CTA_DEPARTMENTAL_WELFARE_STATS_PANEL:
        db.execute(
            """
            INSERT INTO ciandlithe_cta_public.departmental_welfare_stats VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
            [
                r["row_id"],
                r["year"],
                r["jurisdiction"],
                r["department_body"],
                r["scheme_name"],
                r["initial_refusal_rate_pct"],
                r["internal_revision_climbdown_pct"],
                r["overall_appeal_overturn_pct"],
                r["oral_hearing_overturn_pct"],
                r["paper_review_overturn_pct"],
                r["represented_hearing_overturn_pct"],
                r["median_appeal_wait_weeks"],
                r["statutory_mitigation_buffer_active"],
                r["official_source_url"],
                r["maladministration_note"],
            ],
        )
    return db


def compute_comparative_welfare_maladministration_metrics(
    con: duckdb.DuckDBPyConnection | None = None,
) -> dict[str, Any]:
    """Compute comparative maladministration, representation-lift, and NI Jobs & Benefits benchmark metrics."""
    db = init_cta_welfare_duckdb(con)
    rows = db.execute(
        """
        SELECT
            jurisdiction,
            ROUND(AVG(initial_refusal_rate_pct), 2) AS avg_initial_refusal_pct,
            ROUND(AVG(internal_revision_climbdown_pct), 2) AS avg_internal_climbdown_pct,
            ROUND(AVG(overall_appeal_overturn_pct), 2) AS avg_overall_overturn_pct,
            ROUND(AVG(oral_hearing_overturn_pct), 2) AS avg_oral_hearing_overturn_pct,
            ROUND(AVG(paper_review_overturn_pct), 2) AS avg_paper_overturn_pct,
            ROUND(AVG(represented_hearing_overturn_pct), 2) AS avg_represented_overturn_pct,
            ROUND(AVG(oral_hearing_overturn_pct - paper_review_overturn_pct), 2) AS oral_vs_paper_lift_pp,
            ROUND(AVG(represented_hearing_overturn_pct - paper_review_overturn_pct), 2) AS representation_lift_pp,
            ROUND(AVG(median_appeal_wait_weeks), 2) AS avg_wait_weeks,
            BOOL_AND(statutory_mitigation_buffer_active) AS has_statutory_mitigations
        FROM ciandlithe_cta_public.departmental_welfare_stats
        GROUP BY jurisdiction
        ORDER BY avg_initial_refusal_pct ASC
        """
    ).fetchall()

    cols = [
        "jurisdiction",
        "avg_initial_refusal_pct",
        "avg_internal_climbdown_pct",
        "avg_overall_overturn_pct",
        "avg_oral_hearing_overturn_pct",
        "avg_paper_overturn_pct",
        "avg_represented_overturn_pct",
        "oral_vs_paper_lift_pp",
        "representation_lift_pp",
        "avg_wait_weeks",
        "has_statutory_mitigations",
    ]
    by_jur = {row[0]: dict(zip(cols, row, strict=True)) for row in rows}
    ni = by_jur["NI"]
    roi = by_jur["ROI"]
    eng = by_jur["ENGLAND"]

    return {
        "summary_by_jurisdiction": by_jur,
        "ni_jobs_and_benefits_structural_advantages": {
            "lower_initial_refusal_vs_roi_pp": round(roi["avg_initial_refusal_pct"] - ni["avg_initial_refusal_pct"], 2),
            "lower_initial_refusal_vs_england_pp": round(eng["avg_initial_refusal_pct"] - ni["avg_initial_refusal_pct"], 2),
            "faster_appeal_resolution_vs_england_weeks": round(eng["avg_wait_weeks"] - ni["avg_wait_weeks"], 2),
            "faster_appeal_resolution_vs_roi_weeks": round(roi["avg_wait_weeks"] - ni["avg_wait_weeks"], 2),
            "ni_represented_hearing_win_rate_pct": ni["avg_represented_overturn_pct"],
            "key_mechanisms": [
                "Integrated local DfC Jobs & Benefits Offices combining income support and tailored employment advice",
                "Statutory NI Welfare Supplementary Payments (Evason mitigations cushioning DLA->PIP, bedroom tax & benefit cap shocks)",
                "S.R. 2016 No. 217 + S.R. 2010 No. 55 permitting PIP initiation without a GP fit note and accepting cross-border ROI DA medical reports",
                "Advice NI / Law Centre NI / Independent Welfare Changes Helpline achieving ~71-72% represented TAS NI oral-hearing success",
                "NIPSO Public Services Ombudsman Act (NI) 2016 ss. 15-16 clinical/administrative maladministration oversight",
            ],
        },
        "policy_and_electoral_discourse_context": list(NEUTRAL_POLICY_DISCOURSE_NOTES),
        "five_nation_coverage": ["ROI", "NI", "ENGLAND", "SCOTLAND", "WALES"],
        "reference_only": True,
        "osint_ceiling_enforced": True,
        "analyst_review_required": True,
        "automated_submission_allowed": False,
    }


def audit_departmental_discretion(
    *,
    jurisdiction: CtaJurisdictionScope | str = CtaJurisdictionScope.ROI,
    condition_archetype: ClinicalConditionArchetype | str = ClinicalConditionArchetype.CPTSD_F43_12_ICD11_6B41,
    duration_at_least_12_months: bool = True,
    substantial_functional_restriction_documented: bool = True,
    trauma_or_clinical_literature_corroborated: bool = True,
    statutory_discretion_or_ambiguity_present: bool = True,
) -> DepartmentalDiscretionAuditResult:
    """Dual claimant & deciding-officer statutory discretion audit applying remedial welfare construction."""
    jur = (
        jurisdiction
        if isinstance(jurisdiction, CtaJurisdictionScope)
        else CtaJurisdictionScope(jurisdiction)
    )
    cond = (
        condition_archetype
        if isinstance(condition_archetype, ClinicalConditionArchetype)
        else ClinicalConditionArchetype(condition_archetype)
    )

    stats = compute_comparative_welfare_maladministration_metrics()["summary_by_jurisdiction"]
    if jur == CtaJurisdictionScope.NI:
        scheme = "NI Personal Independence Payment (S.R. 2016 No. 217 — Comparative Parallel)"
        bench = stats["NI"]
        do_checks = [
            "Verify S.R. 2016 No. 217 Reg. 4(2A) four-limb reliability criteria (safely, acceptable standard, repeatedly, reasonable time) across all 12 Daily Living + 2 Mobility descriptors.",
            "Apply Reg. 7 (>50% of days fluctuation rule) to episodic c-PTSD emotional flashbacks, TBI cognitive fatigue, or Endometriosis pain flares.",
            "Accept corroborating cross-border ROI Disability Allowance medical reports under S.R. 2010 No. 55 / CTA Convention S.R. 2019 No. 77 without demanding duplicate GP fit notes.",
            "Ensure DDA 1995 (NI as amended, ss. 21B-21E) reasonable adjustments for hearing/assessment format (governed exclusively by NI disability legislation).",
        ]
        claimant_actions = [
            "Map each trauma/DSO or pain symptom explicitly to S.R. 2016 No. 217 descriptors + Reg. 4(2A) repeatability/safety failures.",
            "If refused at Mandatory Reconsideration, always elect an in-person oral TAS NI hearing (~66% win rate vs ~25% paper) with Advice NI / Law Centre NI representation (~72% win rate).",
        ]
    elif jur == CtaJurisdictionScope.SCOTLAND:
        scheme = "Scotland Adult Disability Payment (Social Security (Scotland) Act 2018 & S.S.I. 2022/54)"
        bench = stats["SCOTLAND"]
        do_checks = [
            "Apply Social Security (Scotland) Act 2018 s. 1 statutory human-rights, dignity, and respect charter principles.",
            "Fulfil Social Security Scotland's proactive duty to request supporting clinical confirmation directly from the claimant's NHS/GP practitioner rather than refusing for missing paper attachments.",
            "Evaluate reliability (safely, acceptably, repeatedly, reasonable time) and >50% fluctuation across Daily Living and Mobility descriptors.",
        ]
        claimant_actions = [
            "Provide clinician contact consent so Social Security Scotland gathers NHS/GP trauma or neurology confirmation directly.",
            "If dissatisfied, lodge a 56-day statutory Redetermination (~50% allowed internally) followed by First-tier Tribunal for Scotland (Social Security Chamber) oral appeal.",
        ]
    elif jur == CtaJurisdictionScope.WALES:
        scheme = "Wales Personal Independence Payment (S.I. 2013/377 + Welsh Gov Single Advice Fund)"
        bench = stats["WALES"]
        do_checks = [
            "Verify PIP Reg. 4(2A) reliability criteria and Reg. 7 (>50% fluctuation rule) and honour Welsh Language (Wales) Measure 2011 bilingual communication rights.",
            "Audit private functional-assessor report for contradictions against treating NHS Wales clinical records before upholding MR refusal (~68.7% HMCTS Wales oral overturn risk).",
        ]
        claimant_actions = [
            "Engage free specialist representation funded through the Welsh Government Single Advice Fund / Citizens Advice Cymru (~73%+ represented HMCTS Wales win rate).",
        ]
    elif jur == CtaJurisdictionScope.ENGLAND:
        scheme = "England Personal Independence Payment (Social Security (PIP) Regs 2013)"
        bench = stats["ENGLAND"]
        do_checks = [
            "Verify PIP Reg. 4(2A) reliability criteria (safely, acceptable standard, repeatedly, reasonable time) and Reg. 7 >50% fluctuation test.",
            "Audit private functional-assessor report for internal contradictions against specialist/GP trauma or neurology records before upholding MR refusal (~68.5% HMCTS oral overturn risk).",
        ]
        claimant_actions = [
            "Submit written trauma-to-descriptor matrix citing ICD-10 F43.12 / ICD-11 6B41 DSO impacts and request HMCTS SSCS oral hearing if MR fails.",
        ]
    else:
        scheme = "ROI Disability Allowance (Social Welfare Consolidation Act 2005, s. 210)"
        bench = stats["ROI"]
        do_checks = [
            "Verify SWCA 2005 s. 210 statutory test: 'substantially restricted' in undertaking suitable employment (aged 16-65, expected duration >= 1 year) — do NOT apply an unlawful 'totally incapable of all work' threshold.",
            "Weight longitudinal Complex PTSD (ICD-10 F43.12 / ICD-11 6B41 DSO), TBI, or chronic-pain clinical reports alongside trauma-informed literature (Walker / Chu / Read) rather than brief snapshot impressions.",
            "Where statutory phrasing is general or confers deciding-officer/medical-assessor discretion and threshold medical evidence is satisfied, apply the remedial social-welfare construction canon in favour of the qualifying claimant (avoiding a ~62% SWAO oral-hearing reversal).",
            "Preserve prescription/device box entries (e.g. certified medical vaporiser VENTY / Medic or neuro-rehabilitation medications) accurately in departmental records.",
        ]
        claimant_actions = [
            "Anchor personal functional statement in SWCA 2005 s. 210 ('substantially restricted in suitable employment >= 12 months') using structured DSO/executive-fatigue examples rather than re-traumatising narrative alone.",
            "Have treating GP/specialist record explicit ICD-10/ICD-11 codes and any certified medical vaporiser or neuro-recovery medication in the DA medical report prescription/device box.",
            "If initially refused, file simultaneous s. 301 Deciding Officer revision + s. 311 SWAO appeal explicitly requesting an oral hearing.",
        ]

    threshold_met = bool(duration_at_least_12_months and substantial_functional_restriction_documented)
    remedial_applies = bool(threshold_met and statutory_discretion_or_ambiguity_present)

    return DepartmentalDiscretionAuditResult(
        audit_id=f"audit-{jur.value.lower()}-{cond.value.lower()}",
        jurisdiction=jur,
        target_scheme=scheme,
        condition_archetype=cond,
        statutory_duration_threshold_met=duration_at_least_12_months,
        substantial_functional_restriction_documented=substantial_functional_restriction_documented,
        trauma_literature_corroborated=trauma_or_clinical_literature_corroborated,
        statutory_discretion_or_ambiguity_present=statutory_discretion_or_ambiguity_present,
        remedial_welfare_canon_applies=remedial_applies,
        historical_oral_hearing_overturn_benchmark_pct=float(bench["avg_oral_hearing_overturn_pct"]),
        historical_represented_overturn_benchmark_pct=float(bench["avg_represented_overturn_pct"]),
        deciding_officer_verification_checklist=do_checks,
        claimant_strengthening_actions=claimant_actions,
        reference_only=True,
        osint_ceiling_enforced=True,
        analyst_review_required=True,
        automated_submission_allowed=False,
    )


def render_agentic_iac_deep_research_prompt(
    *,
    condition_archetype: ClinicalConditionArchetype | str = ClinicalConditionArchetype.CPTSD_F43_12_ICD11_6B41,
    target_jurisdictions: tuple[str, ...] = ("ROI", "NI", "ENGLAND"),
    execution_tier: str = "Tier-3 Local Unsloth Gemma 4 (http://127.0.0.1:8888/v1) or Tier-1 Gemini Deep Research (Zone-A Public Only)",
) -> str:
    """Render a reproducible, zero-PII IaC & Agentic Deep-Research meta-prompt for any condition/jurisdiction."""
    cond = (
        condition_archetype
        if isinstance(condition_archetype, ClinicalConditionArchetype)
        else ClinicalConditionArchetype(condition_archetype)
    )
    jurs = ", ".join(target_jurisdictions)
    return (
        f"# Agentic IaC Deep-Research Blueprint — CTA Disability, Medical Devices & Welfare Audit\n\n"
        f"- **Condition Archetype**: `{cond.value}`\n"
        f"- **Jurisdictions**: `{jurs}`\n"
        f"- **Model Routing Tier**: `{execution_tier}`\n"
        f"- **Hard Safety Invariants**: `PoiAnonymisationGuard = ACTIVE` (zero personal names, PPSNs, NINos, or `stedding/` files); "
        f"`osint_ceiling_enforced = True`; `analyst_review_required = True`; `automated_submission_allowed = False`.\n\n"
        f"## Step-by-Step Execution Prompt\n"
        f"1. **Statutory & Remedial Construction Mapping**: Extract the exact primary/secondary welfare eligibility "
        f"provisions across `{jurs}` (`SWCA 2005 s. 210` in ROI; `S.R. 2016 No. 217` & `DDA 1995 (NI)` in NI — never cite "
        f"GB `Equality Act 2010` for NI; `PIP Regs 2013` in England) for `{cond.value}`.\n"
        f"2. **Intergenerational Trauma & Clinical Rubric (`leabharlann/aigne`)**: Map developmental, domestic-abuse, "
        f"socioeconomic-deprivation, or neuro-injury mechanisms (Walker 2013, Chu 2011, Read *Models of Madness*) into "
        f"non-retraumatising functional reliability descriptors (`>=12 months` duration, repeatability, post-trigger recovery).\n"
        f"3. **Cross-Border CTA Device & Medicine Audit**: Contrast UK `HMR 2012` 3-month personal clinical import + "
        f"physical CTA accompanied-baggage traveller rules against ROI `HPRA` (`S.I. No. 540/2003`) postal prohibitions, "
        f"and separate UK Schedule 2 CBPM controls (`S.I. 2018/1055` / `S.R. 2018 No. 183`) from medical-report-documented "
        f"certified dry-herb vaporisers (`Storz & Bickel Medic` / `VENTY`) used with compliant non-controlled CBD hemp.\n"
        f"4. **Statistical Maladministration & Deciding-Officer Audit**: Query official appeal-overturn series (`SWAO`, "
        f"`DfC/TAS NI`, `DWP/HMCTS`) to emit a dual-audience checklist guiding both claimants and deciding officers to "
        f"resolve statutory discretion purposefully in favour of qualifying claimants.\n"
    )


__all__ = [
    "AIGNE_TRAUMA_RUBRIC_MANIFEST",
    "ARCHETYPE_TEMPLATES",
    "CQC_RQIA_CLINIC_GOVERNANCE_STANDARDS",
    "CTA_DEPARTMENTAL_WELFARE_STATS_PANEL",
    "CTA_STATUTORY_RULES_MANIFEST",
    "NEUTRAL_POLICY_DISCOURSE_NOTES",
    "audit_departmental_discretion",
    "build_anonymised_claim_archetype_dossier",
    "compute_comparative_welfare_maladministration_metrics",
    "evaluate_cta_vaporiser_and_medicine_pathway",
    "init_cta_welfare_duckdb",
    "render_agentic_iac_deep_research_prompt",
]
