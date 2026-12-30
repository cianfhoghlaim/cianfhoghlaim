## ADDED Requirements

### Requirement: Canonical Catalog Deduplication and Orphaned Span Re-Keying
The private case engine SHALL reconcile legacy duplicate `case_*` and `belfast_*` shadow rows by re-keying their `case_multimodal_spans` rows to canonical case IDs and pruning shadow catalog rows.

#### Scenario: Orphaned spans re-keyed to canonical IDs
- **WHEN** `reconcile_canonical_catalog_and_spans` executes on a database containing spans under `case_eric_case`, `case_belfast`, or `case_nihe`
- **THEN** those spans are re-keyed to `eric_employer_breach`, `qub_equality_act_nipso`, and `belfast_nihe_homelessness_intimidation` respectively with zero span loss.

### Requirement: Full-Modality Document and Messaging Chat Extraction
The vault extractor SHALL extract paragraph and table spans from `.docx`, `.md`, `.txt`, and extensionless UTF-8 notes, and SHALL parse WhatsApp `.txt` and Telegram Desktop `.json`/`.html` exports into `ciandlithe_private.case_messaging_chronology` without mutating raw source files.

#### Scenario: WhatsApp and Telegram exports parsed with Track Isolation
- **WHEN** `parse_messaging_exports` reads a WhatsApp `.txt` export containing threat-to-life cues and shared-work contract messages
- **THEN** threat messages are tagged `CRIMINAL_HOLD` with `safety_hold = TRUE` and shared-work messages are tagged `CIVIL_CONTRACT_QUANTUM_MERUIT`.

### Requirement: Five-Domain Statutory Fidelity and Standing Firewall
The statutory planner SHALL enforce ROI PIAB Act 2003 s. 3(d) clinical-negligence exemption warnings, separate `CLAIMANT_DIRECT` from `FAMILY_SIBLING_ADM_2015` standing lanes, enforce NI `DDA 1995` fidelity, enforce NIHE `Art. 11A/11B` 21-day clocks and `p. 7` Instagram archiving guards, and apply cross-border Galway/London/Belfast forum-selection cautions around Worldwide Freezing Orders.

#### Scenario: ROI clinical negligence flags PIAB s. 3(d) exemption
- **WHEN** `roi_hse_clinical_negligence_and_family_iatrogenic_harm` is evaluated by `case_statistical_planner`
- **THEN** it selects `roi_hse_clinical_negligence_high_court` in `EUR` and warns that PIAB does not apply or pause the 2-year limitation clock.
