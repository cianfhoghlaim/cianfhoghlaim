# Tasks: Bangor Case Cluster & NI Healthcare Redress Agent Architecture (`BLIP-NI-2026-014`)

- [x] 1. Update `osint_allowlist.yaml` and create `ni_primary_care_welfare.py` allowlisted `dlt` source with offline fallback.
- [x] 2. Add zero-egress BAML schema `baml_src/sruth/ciandlithe/ni_primary_care_and_mchp_enforcement.baml` pinned to `UnslothVaultOnly` (`:8888`).
- [x] 3. Implement `sruth/ciandlithe/agents/verifiers/mchp_lexical_firewall.py` (deterministic MCHP linter, `ProbityForkEvaluator`, DDA s. 25 `6m-1d` watchdog, April 2026 Vento bands).
- [x] 4. Fix extensionless plain-text intake in `private_case_engine.py`, classify the 4 Bangor cases under `bangor_ni_umbrella` (with legacy aliases), and upgrade `gdocs_legal_merger.py` + cross-artifact links.
- [x] 5. Expand Bangor email/SMS/IG discovery patterns in `dlt_sources/local/email_correspondence.py` and `evidence_nlp_lexicon.py`.
- [x] 6. Implement `bangor_clinical_forensics.py` (`clinical_forensics` schema, SQL Views A & B, embedded FalkorDBLite/JSON evidentiary graph) and `bangor_cluster_pipeline.py` (4 Bangor packs + Compartments A/B/C + Track 5 CTA/NIHE).
- [x] 7. Add `ni_healthcare_redress_strategist` ADK agent, 4 statutory procedural tracks, CLI stages (`sync-gdoc`, `bangor-forensics`, `mchp-lint`, `build-bangor-packs`), Duck Triad SQL presets `15`–`18`, `bangor_ni_umbrella` UI filter, `/opsx-ni-enforce` skill, `.agents/hooks/zero_egress_gate.py`, and docs.
- [x] 8. Pass `openspec validate --strict`, pytest Phases 6–9, `py_compile`, frontend typecheck, and live local zero-egress `stedding/` execution.
