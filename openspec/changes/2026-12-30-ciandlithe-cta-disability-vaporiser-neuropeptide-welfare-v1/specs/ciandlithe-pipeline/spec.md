## ADDED Requirements

### Requirement: Anonymised CTA Disability, Medical Vaporiser and HMR 2012 Personal-Import DLT Ingestion
The `ciandlithe` pipeline SHALL provide an OSINT-allowlisted DLT source `cta_disability_meds_and_welfare_stats_source` with deterministic `USE_LOCAL_SCRAPES=true` offline fallback covering `ROI` Disability Allowance, the comparative `NI` PIP parallel, certified medical vaporisers, `HMR 2012` personal medicine rules, and comparative welfare appeal statistics.

#### Scenario: Offline DLT manifest passes OSINT allowlist audit and emits all four resources
- **WHEN** `cta_disability_meds_and_welfare_stats_source` is linted with `osint_audit()` and materialised with `USE_LOCAL_SCRAPES=true`
- **THEN** `osint_audit()` MUST return `0` offending URLs
- **AND** the source MUST emit non-empty rows for `cta_statutory_disability_and_medicine_rules`, `cta_departmental_welfare_statistics`, `aigne_intergenerational_trauma_rubric`, and `cqc_rqia_regulated_cbpm_clinic_governance_standards`
- **AND** every NI row MUST cite Northern Ireland instruments (`DDA 1995 (NI)` and `S.R. 2016 No. 217`) without citing GB `Equality Act 2010` or GB DWP regulations.

### Requirement: PoI-Guarded Pydantic v2 Intergenerational Trauma and CTA Compliance Schemas
The system SHALL provide pure Pydantic v2 schemas and `@structured_extractor` callables in `schemas_src/extractors/sruth_cta_disability_welfare.py` mapping intergenerational trauma and chronic disability archetypes to statutory functional descriptors while rejecting unredacted Person-of-Interest identifiers.

#### Scenario: Unredacted PPSN or UK National Insurance Number is rejected
- **WHEN** `AnonymisedTraumaFunctionalEvidence` validates a payload containing an Irish PPSN pattern or UK National Insurance Number pattern
- **THEN** the `PoiAnonymisationGuard` validator MUST raise a `ValidationError` preventing ingestion or export.

#### Scenario: CTA non-controlled POM and vaporiser evaluator enforces statutory distinctions
- **WHEN** `evaluate_cta_vaporiser_and_medicine_pathway` evaluates `Cerebrolysin` postal delivery to `ROI` versus `UK` postal import followed by CTA accompanied-baggage travel
- **THEN** it MUST mark direct `ROI` postal/courier import as prohibited under `S.I. No. 540/2003` / HPRA rules, mark `UK` 3-month personal clinical import plus CTA physical accompanied-baggage carry as eligible subject to medical documentation, and set `osint_ceiling_enforced = True`, `analyst_review_required = True`, and `automated_submission_allowed = False`.

### Requirement: Comparative Welfare Maladministration Engine and Remedial-Discretion Audit Rubric
The system SHALL compute multi-year comparative disability-welfare refusal, internal revision, and oral-hearing appeal overturn metrics across `ROI`, `NI`, and `England` and provide a dual claimant and deciding-officer remedial statutory-discretion audit rubric.

#### Scenario: Deciding-officer audit flags high appeal-overturn risk when s. 210 criteria are met
- **WHEN** `audit_departmental_discretion` evaluates an anonymised `CPTSD_F43_12_ICD11_6B41` submission satisfying 12-month duration and substantial occupational restriction with clinical corroboration
- **THEN** it MUST set `remedial_welfare_canon_applies = True`, report jurisdiction-specific historical oral-hearing overturn benchmarks, and prohibit automated form submission (`automated_submission_allowed = False`).

### Requirement: Separated Endometriosis CBD Vaporiser, Type 1 Diabetes and Anti-Retraumatisation Shield
The system SHALL model standalone `ENDOMETRIOSIS_PELVIC_PAIN`, `TYPE_1_DIABETES_METABOLIC`, and `MINIMISED_INVISIBLE_FLUCTUATING_TRAUMA_ADJACENT` archetypes alongside a `FrontlineAntiRetraumatisationShield` countering ultra vires decline-first cost-gatekeeping and forced frontline trauma disclosure.

#### Scenario: Frontline anti-retraumatisation shield emits zero-PII GDPR and ultra vires rebuttal
- **WHEN** `build_frontline_antiretraumatisation_shield` is invoked for `ENDOMETRIOSIS_PELVIC_PAIN`, `TYPE_1_DIABETES_METABOLIC`, or `MINIMISED_INVISIBLE_FLUCTUATING_TRAUMA_ADJACENT`
- **THEN** it MUST return a `FrontlineAntiRetraumatisationShield` citing statutory adjudicator independence (`SWCA 2005 s. 300` in ROI; `S.R. 2016 No. 217` & `DDA 1995 (NI)` in NI without citing GB `Equality Act 2010`) and `GDPR Art. 5(1)(c), 15, 16`
- **AND** enforce `contains_unredacted_pii = False`, `osint_ceiling_enforced = True`, `analyst_review_required = True`, and `automated_submission_allowed = False`.
