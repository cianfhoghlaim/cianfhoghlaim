# Bangor Case Cluster & NI Healthcare Redress Agent Architecture (`BLIP-NI-2026-014`)

> **Governance**: Strictly sanitized architecture reference (`LICENSE.md §5.2` PoI compliant; zero private `stedding/` names or case text in Git). Every statutory model, ADK agent spec, and dossier exporter enforces `osint_ceiling_enforced = True`, `analyst_review_required = True`, and `automated_submission_allowed = False`.

## 1. Unified 4-Case `bangor_ni_umbrella`
1. `bangor_castle_park_medical_redress` (`private_case_evidence/belfast/castle_park`) — Castle Park Medical, Bangor primary care / GP / HSC redress.
2. `bangor_13_belfast_road` (`private_case_evidence/belfast/belfast_road`) — 13 Belfast Road, Bangor shared-accommodation disability/speech harassment & sealed Track B food-tampering hold (extensionless UTF-8 plain-text intake rescue).
3. `bangor_56_dufferin_avenue` (`private_case_evidence/belfast/dufferin_avenue`) — 56 Dufferin Avenue, Bangor stalking, acoustic/noise thresholds (`34 dBA`), disability hostility & reflex-epilepsy regression.
4. `bangor_shared_tenancy_and_council` (`private_case_evidence/belfast/bangor_repo_tracked`) — Bangor shared-tenancy master roadmap (*Southwark LBC v Mills*, DARVO, *talem qualem*, JSB NI Green Book 6th Ed., LSANI Reg. 34).

Legacy aliases (`belfast_castle_park`, `belfast_dufferin_avenue`, `belfast_bangor_repo_tracked`) resolve cleanly via `resolve_case_id_alias()`.

## 2. Core Components
- **Allowlisted Zone-A DLT Source**: `sruth/ciandlithe/dlt_sources/ciandlithe/northern_ireland/medicine/ni_primary_care_welfare.py` (19 statutory entries including `S.R. 2004/140` body + Sch. 5, `S.R. 2004/149`, `S.R. 2008/434`, `S.R. 2010/376`, `S.R. 2010/222`, `S.R. 2022/109`, `DDA 1995`, `2016 c. 4 (N.I.)`, `DPA 2018`, `S.I. 2012/1916` Reg. 225, `S.R. 1976/175`, `S.R. 2016/216-221`, `S.R. 2019/77`, `S.I. 1988/1990`).
- **Zero-Egress Pydantic v2 + HF Transformers Schema**: `schemas_src/sruth/ciandlithe/ni_primary_care_and_mchp_enforcement.py` pinned to loopback `UnslothVaultOnly` (`http://127.0.0.1:8888/v1`).
- **Deterministic Verifier**: `sruth/ciandlithe/agents/verifiers/mchp_lexical_firewall.py` (1 Jan 2026 HSC MCHP lexical firewall, `ProbityForkEvaluator` Branch A/B + SPPG vs NIMDTA RO routing, `(act_date + 6 months) - 1 day` DDA s. 25 deadline, 6 April 2026 Ninth Addendum *Vento* bands).
- **Clinical Forensics & Evidentiary Graph**: `sruth/ciandlithe/case_studies/bangor_clinical_forensics.py` (`clinical_forensics` schema + Views A & B + embedded property graph).
- **3-Compartment & Dual-Track Dossiers**: `sruth/ciandlithe/case_studies/bangor_cluster_pipeline.py`.
- **CLI Stages**: `vault_cli --stage {sync-gdoc,bangor-forensics,mchp-lint,build-bangor-packs}`.
- **ADK Specialist Agent**: `ni_healthcare_redress_strategist` (`agents/adk/agent_registry.py`).
- **Duck Triad UI & SQL Presets**: `bangor_ni_umbrella` filter pill in `CaseVisualiserPanel.tsx` + SQL presets `15`–`18`.
