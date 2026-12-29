## ADDED Requirements

### Requirement: Zero-Egress NI Primary Care and CTA Welfare Statutory Ingestion
The `ciandlithe` pipeline SHALL ingest allowlisted Northern Ireland primary care, Performers List, DDA 1995, NIPSO, UK GDPR/DPA 2018, CTA welfare, and NIHE housing statutory instruments via `dlt` with offline deterministic fallback.

#### Scenario: Manifest covers Schedule 5 and unapplied amending rules
- **WHEN** the `ni_primary_care_welfare_source` manifest is inspected or executed with `USE_LOCAL_SCRAPES=true`
- **THEN** it includes `S.R. 2004 No. 140` (body and Schedule 5 separately), `2022 c. 3 (N.I.)`, `S.R. 2022 No. 109`, `S.R. 2004 No. 149`, amending rules `S.R. 2008 No. 434` and `S.R. 2010 No. 376`, `S.R. 2010 No. 222`, `DDA 1995`, `S.I. 2006/312 (N.I. 1)`, `2016 c. 4 (N.I.)`, `DPA 2018`, `S.I. 2012/1916` Reg. 225, `S.R. 2010 No. 55`, `S.R. 2016` Nos. `216`, `217`, `221`, `S.R. 2019 No. 77`, and `S.I. 1988/1990 (N.I. 23)`.

### Requirement: Extensionless Artifact Rescue and Bangor Umbrella Classification
The private case intake engine SHALL index extensionless UTF-8 plain-text artifacts and group all four Bangor case folders under `umbrella_group = "bangor_ni_umbrella"` with backward-compatible legacy ID aliases.

#### Scenario: Extensionless plain-text note for 13 Belfast Road is indexed
- **WHEN** `hydrate_private_case_studies` scans a vault containing extensionless UTF-8 plain-text file `private_case_evidence/belfast/belfast_road`
- **THEN** it indexes the file under `bangor_13_belfast_road` (`umbrella_group = "bangor_ni_umbrella"`) without dropping it for lacking a file suffix.

### Requirement: 1 January 2026 HSC MCHP Lexical Firewall
The pipeline SHALL enforce deterministic lexical separation across outbound Compartments A, B, and C so that litigation-freeze tokens never enter MCHP, SPPG Honest Broker, or NIPSO drafts.

#### Scenario: Forbidden litigation tokens blocked on MCHP-sensitive forums
- **WHEN** `deterministic_mchp_lint` audits a draft targeting `FORUM_PRACTICE_MCHP_STAGE1_2`, `FORUM_SPPG_HONEST_BROKER`, or `FORUM_NIPSO_S15_S16` containing tokens such as `County Court`, `Civil Bill`, `Section 25`, `Vento`, or `damages`
- **THEN** it returns the offending tokens so dispatch is blocked, while allowing pure UK GDPR Art. 15 and GMS Schedule 5 contractual language.

### Requirement: Binary EHR Audit-Log Probity Fork and Responsible Officer Routing
The pipeline SHALL evaluate EMIS Web / Vision `VIEW_ATTACHMENT` timestamps relative to the consultation timestamp and route Performers List referrals by clinician grade.

#### Scenario: Zero prior attachment views triggers Branch A probity fork
- **WHEN** `clinician_verbal_read_claim` is true and zero matching `VIEW_ATTACHMENT` rows exist at or before `consultation_iso`
- **THEN** `ProbityForkEvaluator` emits `BRANCH_A_PROBITY_DISHONESTY` with GMC Good Medical Practice 2024 paragraphs `[43, 45, 69, 70, 81, 82]` and `FACTUAL_RECTIFICATION_ADDENDUM`.

#### Scenario: GP Registrar routes to NIMDTA Responsible Officer
- **WHEN** `clinician_role` is `GP_REGISTRAR_TRAINEE`
- **THEN** `performers_list_ro_target` is `FORUM_NIMDTA_REGISTRAR_RO` per `S.R. 2010 No. 222` Schedule 1 Part 1 paragraph 5.

### Requirement: Deterministic DDA 1995 Section 25 Six-Month-Less-One-Day Watchdog
The pipeline SHALL compute the Northern Ireland County Court DDA 1995 Part III limitation deadline deterministically as `(act_date + 6 months) - 1 day` per Schedule 3 Part II Paragraph 6(1) and classify injury-to-feelings persuasively against the 6 April 2026 Ninth Addendum Vento bands.

#### Scenario: Six-month-less-one-day deadline calculation
- **WHEN** `compute_dda_s25_hard_deadline("2026-11-10")` is called
- **THEN** it returns `"2027-05-09"` with `Equality Act 2010` excluded.
