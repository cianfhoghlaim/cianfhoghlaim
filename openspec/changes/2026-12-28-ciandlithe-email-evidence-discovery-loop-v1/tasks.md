# Tasks: CIANDLITHE Multi-Provider Email Ingestion, NLP Evidence-Discovery Loop & Statistical Case Planner v1

- [x] 1.1 Create and validate OpenSpec bundle (`proposal.md`, `tasks.md`, `specs/ciandlithe-email-evidence-loop/spec.md`)
- [x] 2.1 Add Infisical URI templates to `sruth/ciandlithe/.infisical.env` and create `_vault_email_accounts.example.yaml`
- [x] 2.2 Implement `vault_email_accounts_source.py` (`@dlt.source(name="ciandlithe_vault_email")`) with 5 merge resources and zero-egress firewall
- [x] 2.3 Implement `email_browser_exporter.py` with strict HTTPS allowlist and HITL Chrome CDP gates
- [x] 3.1 Update `private_case_engine.py` `CURATED_CASE_PROFILES` to cover all 15 `private_case_evidence` paths (including `belfast/qub_disability_advisor_equality_act_breach`)
- [x] 3.2 Expand `dlt_sources/local/email_correspondence.py` with NI/ROI housing, deposit escrow, hospital, and policing domains/regexes
- [x] 3.3 Add `ExtractCaseSearchIntelligence` (`client UnslothVaultOnly`) to `private_case_and_email_chronology.baml` and implement `evidence_nlp_lexicon.py`
- [x] 4.1 Extend `dlithe_vault_exhibits_flow.py` with local-only `ciandlithe_private_emails` LanceDB hybrid RRF table spec
- [x] 4.2 Implement `email_evidence_loop.py` multi-pass iterative discovery loop with incapacity-window scoring and `email_discovery_hits` audit table
- [x] 5.1 Update `osint_allowlist.yaml` and add `ni_tenancy_deposit_and_eviction.py` OSINT source
- [x] 5.2 Add `ni_tenancy_deposit_and_unlawful_eviction` track to `litigation_reference_models.py` and DoK/incapacity tolling + NIPSO non-stay warning to `vault_labeler.py`
- [x] 5.3 Implement `case_statistical_planner.py` computing corroboration, latency, contradiction density, and currency-locked P10/P50/P90 ranges
- [x] 6.1 Add `email-sync`, `extract-lexicon`, `discover-emails`, and `case-stats` stages to `vault_cli.py`
- [x] 6.2 Wire Marimo notebook `45_unified_deep_research_and_ciandlithe_cases.py`, Hono bridge/routes, and `/ciandlithe/workbench` `EmailDiscoveryAndStatsPanel.tsx`
- [x] 7.1 Add `test_phase6_email_discovery_and_stats.py` and verify OpenSpec, licence lint, pytest suite, and web typecheck
