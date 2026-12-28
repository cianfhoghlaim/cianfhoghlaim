# Capability: CIANDLITHE Email Evidence Discovery Loop

## ADDED Requirements

### Requirement: Zero-Egress Multi-Provider Protected Email Ingestion
The system SHALL ingest exported emails from Hotmail/Outlook.com, Gmail, iCloud Mail, and Microsoft 365 (`.mbox`, `.eml`, `.emlx`, `.html`, printed multi-turn PDFs, and optional read-only IMAP/OAuth sync configured strictly via Infisical URI references) into a local zero-egress DuckDB database (`ciandlithe_private_email`) using `dlt` merge disposition, preserving full message bodies (> 2,000 characters), RFC-5322 thread headers, and SHA-256 attachment custody.

#### Scenario: Cloud destination rejected for private vault email ingestion
- **WHEN** `ciandlithe_vault_email_source` is invoked with a remote cloud destination or non-loopback endpoint
- **THEN** `enforce_private_vault_destination_firewall()` SHALL raise `ZeroEgressViolationError`
- **AND** no message content or secret value SHALL leave the local host

#### Scenario: Browser export enforces strict HTTPS allowlist and HITL gates
- **WHEN** `email_browser_exporter` is asked to navigate to a URL outside the allowlisted mail/privacy hosts
- **THEN** it SHALL raise `DisallowedDomainError`
- **AND** it SHALL NOT automate passwords, MFA challenges, or CAPTCHAs

### Requirement: Evidence-to-Search-Intelligence NLP Lexicon Across All 15 Case Roots
The system SHALL index all 15 `private_case_evidence` vault paths under `CURATED_CASE_PROFILES` and extract structured search entities (contacts, domains, counterparties, `CRIMINAL_HOLD`-quarantined suspects/associates, reference numbers such as `NI31001306`, postcodes such as `BT12 7AS`, claimant aliases, vernacular phrases, and medical-incapacity date windows) into `ciandlithe_private.case_search_entities` and multi-dialect query packs in `ciandlithe_private.case_email_search_queries`.

#### Scenario: Deterministic extraction of deposit reference and incapacity window
- **WHEN** `evidence_nlp_lexicon` processes a Belfast Earlscourt Street case artifact mentioning `56 Earlscourt Street`, `BT12 7AS`, and September 2024 RVH hospitalisation
- **THEN** it SHALL emit structured `ADDRESS_OR_POSTCODE` and `INCAPACITY_DATE_WINDOW` entities
- **AND** it SHALL compile `duckdb_fts`, `lancedb_hybrid_rrf`, `gmail_query`, and `outlook_m365_kql` query packs

### Requirement: Iterative Multi-Pass Email Discovery Loop
The system SHALL execute a multi-pass discovery loop (`email_evidence_loop.py`) scoring messages across exact reference match, normalized hybrid vector/FTS RRF score, actor/domain match, unseen medical-incapacity window flag, and thread/iOS SMS proximity, propagating newly discovered references and thread IDs from Pass `k` into Pass `k+1`.

#### Scenario: Unseen TDS NI deposit notice discovered and expands to prior thread
- **WHEN** the loop executes against a synthetic mailbox containing a `16/03/2025` `info@tdsnorthernireland.com` notice referencing `NI31001306` and an earlier registration email referencing `NI31001306`
- **THEN** Pass 1 SHALL discover the unseen notice with `incapacity_window_unseen_flag = True` and stage it as `AUTO_STAGED_PENDING_HITL` when score >= 0.80
- **AND** Pass 2 SHALL harvest `NI31001306` and link the earlier registration email

### Requirement: NI Tenancy Deposit and Statistical Case Planner
The system SHALL provide currency-locked (`GBP`/`EUR`) reference models for NI tenancy deposits, unlawful eviction (`Rent (NI) Order 1978 Art. 54`), `Limitation (NI) Order 1989` incapacity/DoK review, and NIPSO non-stay warnings, plus `case_statistical_planner.py` analytics with `reference_only = True` and `automated_submission_allowed = False`.

#### Scenario: Statistical planner flags single-source gaps and NIPSO non-stay
- **WHEN** `compute_case_statistical_estimates()` runs for an NI tenancy/lockout case with an overlapping NIPSO review
- **THEN** it SHALL emit P10/P50/P90 timeline and GBP quantum ranges
- **AND** it SHALL flag `nipso_non_stay_warning = True` and `automated_submission_allowed = False`
