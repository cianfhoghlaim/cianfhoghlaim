# Proposal: Bangor Case Cluster & NI Healthcare Redress Agent Architecture (`BLIP-NI-2026-014`)

## Summary
Integrate the `BLIP-NI-2026-014` (**NI Healthcare Redress Agent Architecture**) blueprint as the authoritative statutory and forensic baseline for the Northern Ireland **Bangor Case Cluster** (`bangor_ni_umbrella`) inside `sruth/ciandlithe`:

1. `bangor_castle_park_medical_redress` (`private_case_evidence/belfast/castle_park`) — Castle Park Medical, Bangor primary care / GP / HSC redress.
2. `bangor_13_belfast_road` (`private_case_evidence/belfast/belfast_road`) — 13 Belfast Road, Bangor shared-accommodation disability/speech-accessibility harassment & food-tampering intimidation (rescuing extensionless plain-text artifacts previously skipped by intake).
3. `bangor_56_dufferin_avenue` (`private_case_evidence/belfast/dufferin_avenue`) — 56 Dufferin Avenue, Bangor stalking, acoustic/noise law, disability hostility & reflex-epilepsy regression.
4. `bangor_shared_tenancy_and_council` (`private_case_evidence/belfast/bangor_repo_tracked`) — Bangor shared-tenancy harassment, acoustic thresholds, DARVO, Ards & North Down Borough Council & LSANI master roadmap.

## Why
- Earlier curated case profiles stubbed `castle_park` and `dufferin_avenue` as generic Belfast housing and skipped extensionless `belfast_road` (`13 Belfast Road, Bangor`).
- Clinical barriers documented at Castle Park Medical (`COGNITIVE_REFLEX_EPILEPSY`, `CPTSD`, `CERVICAL_SKULL_INJURY`, `TMJ_NERVE`, `UNILATERAL_HEARING_LOSS_VOLUME`) directly corroborate *talem qualem* causation and auxiliary-aid speech protections across 13 Belfast Road and 56 Dufferin Avenue.
- Northern Ireland primary care redress under `S.R. 2004 No. 140` / `S.R. 2004 No. 149` / `S.R. 2010 No. 222` / `DDA 1995 (NI)` / `1 January 2026 NIPSO HSC MCHP` requires strict lexical compartmentalisation (preventing legal-action cessation triggers), deterministic EHR audit-log probity-fork routing (`DoH/SPPG RO` vs `NIMDTA RO`), and a hard `(act_date + 6 months) - 1 day` County Court limitation watchdog.

## Scope & Governance
- Zero-egress `PRIVATE_VAULT` isolation: zero cloud LLM calls on `stedding/` artifacts (`UnslothVaultOnly` loopback `http://127.0.0.1:8888/v1` + deterministic local Python).
- Hard `LICENSE.md §5.2` PoI compliance: zero non-public personal names or identifiers in Git-tracked files.
- No auto-submission: all statutory models, ADK specs, and dossier exporters enforce `osint_ceiling_enforced = True`, `analyst_review_required = True`, and `automated_submission_allowed = False`.
- NI statutory fidelity: zero GB `Equality Act 2010`, NHS England ICB, or DWP instruments on NI claims.
