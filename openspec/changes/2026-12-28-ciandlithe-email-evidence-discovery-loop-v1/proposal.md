# Proposal: CIANDLITHE Multi-Provider Email Ingestion, NLP Evidence-Discovery Loop & Statistical Case Planner v1

- **Change ID:** `2026-12-28-ciandlithe-email-evidence-discovery-loop-v1`
- **Realm / Flow:** `sruth/ciandlithe` + `dlt_sources/local` + `baml_src/sruth/ciandlithe` + `notebooks/` + `web/hono-api` + `web/apps/cianfhoghlaim-nua`
- **Created:** `2026-12-28`

## Why

Critical incoming emails across Hotmail/Outlook.com, Gmail, iCloud Mail, and Microsoft 365 (for example, the 16 March 2025 TDS Northern Ireland deposit-protection expiry notice `NI31001306` for `56 Earlscourt Street, Belfast BT12 7AS`) can go unseen during medical recovery (such as post-September 2024 RVH West Belfast TBI recovery) while disputes, unlawful eviction/lockout allegations, PSNI threat-to-life notices, and NIPSO reviews are underway. Manually reviewing years of messages across multiple providers is unreliable and error-prone.

## What Changes

1. **Protected Multi-Provider Email Accounts & Zero-Egress `dlt` DuckDB Ingestion**:
   - Infisical URI templates in `sruth/ciandlithe/.infisical.env` and `sruth/ciandlithe/dlt_sources/local/_vault_email_accounts.example.yaml` (Hotmail/Outlook.com, Gmail, iCloud Mail, M365 QUB/UoG/DkIT/UCL).
   - `sruth/ciandlithe/dlt_sources/local/vault_email_accounts_source.py`: zero-egress `@dlt.source(name="ciandlithe_vault_email")` yielding 5 merge-mode resources (`email_accounts_registry`, `email_messages`, `email_attachments`, `email_threads`, `ios_message_cross_timeline`) into local DuckDB (`ciandlithe_private_email`), preserving full bodies (> 2,000 chars) and SHA-256 chain of custody.
   - `sruth/ciandlithe/dlt_sources/local/email_browser_exporter.py`: strict HTTPS-allowlisted HITL Chrome CDP / Playwright export & targeted webmail query harvest assistant (never automates passwords, CAPTCHAs, or MFA).
2. **All-15-Paths Case Catalog & Zero-Egress NLP Search-Intelligence Loop**:
   - Explicit `CURATED_CASE_PROFILES` in `private_case_engine.py` covering all 15 `private_case_evidence` vault roots (fixing the `belfast/` path prefix on `qub_equality_act_nipso`).
   - Expanded UK/NI/ROI housing, deposit escrow, hospital, and policing domains/regexes in `dlt_sources/local/email_correspondence.py`.
   - Zero-egress BAML schema `ExtractCaseSearchIntelligence` (`client UnslothVaultOnly`) + deterministic `evidence_nlp_lexicon.py` building `case_search_entities` and `case_email_search_queries` (DuckDB FTS, LanceDB RRF, Gmail query, Outlook/M365 KQL).
3. **Closed-Loop Iterative Email Discovery Engine**:
   - Local-only LanceDB hybrid vector/BM25 RRF spec `ciandlithe_private_emails` in `dlithe_vault_exhibits_flow.py`.
   - `email_evidence_loop.py` executing multi-pass discovery (`Pass k -> Pass k+1`), boosting unseen messages in medical-incapacity windows and promoting high-confidence hits (`>= 0.80`) as `AUTO_STAGED_PENDING_HITL`.
4. **NI Tenancy Deposit / Unlawful Eviction Models & Statistical Case Planner**:
   - Allowlisted `ni_tenancy_deposit_and_eviction.py` OSINT source (`osint_ceiling_enforced = True`).
   - `ni_tenancy_deposit_and_unlawful_eviction` track in `litigation_reference_models.py` + `compute_limitation_deadlines()` incapacity/DoK tolling and NIPSO non-stay warning in `vault_labeler.py`.
   - `case_statistical_planner.py` computing corroboration density, response latency, contradiction density, and currency-locked P10/P50/P90 timelines & quantum ranges.
5. **CLI, Notebook & Workbench Integration**:
   - 4 new `vault_cli.py` stages (`email-sync`, `extract-lexicon`, `discover-emails`, `case-stats`).
   - Marimo notebook `45` section, Hono API endpoints (403-locked in `PUBLIC_READONLY_MODE`), and `/ciandlithe/workbench` `EmailDiscoveryAndStatsPanel.tsx`.

## Dependencies

`Blocked by: none`
`Affected repos: cianfhoghlaim`
