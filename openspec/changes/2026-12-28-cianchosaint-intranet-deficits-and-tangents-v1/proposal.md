# Change: Cianchosaint Multi-Corpus Bottleneck Remediation & Secure Intranet Self-Directed Tangents

> **Change ID:** `2026-12-28-cianchosaint-intranet-deficits-and-tangents-v1`  
> **Scope:** `sruth/cianchosaint/` (BUSL-1.1 v2 British-Isles public-sector OSINT & air-gapped sovereign intranet)  
> **Status:** In Progress

## Why

Auditing `leabharlann/gemini_deep_research/{politics,law,technology}`, Google Docs (`FOSS Police Data Request Automation`, `UK-Ireland Darknet Propaganda Dynamics`, `NI Stalking Legal Data Architecture`, `Apple Patents, Security, and Geopolitics`), and `sruth/cianchosaint/docs/source-catalogue/` revealed five high-impact operational bottlenecks:

1. **Investigator-side statutory gap:** Frontline form tools (`ga`, `psni`, `met`) stop at Stage-0 citizen intake instead of supporting statutory platform production dossiers (UK IPA/COPO vs ROI EU e-Evidence `(EU) 2023/1543` + *Dwyer*/*Quirke*), mandatory Non-Disclosure (Gag) Order flags, multi-locus *PfSA (NI) 2022* F.O.U.R. / SPO dossiers, Two-Stage Group-Topology ring stratification, and seized HTML chat-export XSS/`CVE-2026-107181` sanitization.
2. **Volatile in-memory state:** `LongRunningStore(":memory:")`, `PoliticalGraphStore`, and collaboration managers lose state across shift handovers and restarts instead of using durable SQLite WAL storage with 5x5x5 NIM grading.
3. **Stale Bailo registry & placeholder Stroom tool:** `uk/bailo/model_registry.py` still listed retired foreign/cloud `minimax-m3` and `gemini-2.5-pro`; `tools/stroom_query.py` returned `placeholder: True, row_count: 0`; no programmatic Gaffer `BUSL-1.1` / Sub-Judice Political-Casework Firewall existed.
4. **Missing British-Isles devolved/oversight sources:** Police Scotland, Ministry of Defence Police (`MDP`), PONI, Fiosrú / Garda Inspectorate, IOPC, NPCC, JIO, Crown Dependencies CTA agreements, and UK–ROI asymmetric cyber/OSA seams (`MI5/GCHQ-NCA JOC` ↔ `SDU/GNCCB/J2/NSAC/NCSC-IE`; `Ofcom` ↔ `Coimisiún na Meán`).
5. **No secure intranet private-clone & tangent kit:** Agencies cloning onto an air-gapped intranet lacked a zero-egress bootstrap verifier, `intranet_sources_overlay.yaml` boundary validator, transfer bundle manifest exporter, and automated tangent scaffolder.

## What Changes

- Add `sruth/cianchosaint/meaisinfhoghlaim/investigator_workbench/` (`platform_production_and_spo.py`, `chat_and_device_sanitizer.py`).
- Add `sruth/cianchosaint/meaisinfhoghlaim/intranet_governance/` (`shift_handover_and_nim.py`, `bailo_gaffer_intranet_gates.py`).
- Upgrade `sruth/cianchosaint/dlt_sources/cianchosaint/uk/bailo/model_registry.py` to Sovereign Gemma 4 + Zone-A Google AI Ultra chain with zero `minimax-m3` / `gemini-2.5-pro` remnants.
- Upgrade `sruth/cianchosaint/agents/cianchosaint/tools/stroom_query.py` to query the live local SQLite Stroom event sink (falling back cleanly if empty).
- Add `sruth/cianchosaint/dlt_sources/cianchosaint/oversight_and_devolved/british_isles_oversight_and_devolved_sources.py`.
- Add `sruth/cianchosaint/agents/cianchosaint/tools/intranet_investigator_tools.py` and register in `tools/__init__.py` and all 6 root agents (`ga`, `psni`, `met`, `intel`, `mod`, `idf`).
- Add `sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py` (`verify-airgap`, `validate-overlay`, `export-bundle-manifest`, `scaffold-tangent`).
- Author `sruth/cianchosaint/docs/SECURE-INTRANET-CLONE-AND-TANGENTS-PLAYBOOK.md` and update `sruth/cianchosaint/README.md`, `HOW-BRITISH-ISLES-INTELLIGENCE-DEFENCE-POLICING-ENTITIES-USE-CIANCHOSAINT.md`, and `TANGENT-FORK-PROMPT-TEMPLATE.md`.

## Impact

- Zero cross-`sruth` Python imports.
- Zero external cloud egress when `INTRANET_AIRGAP_MODE=1` or `ClearanceScope != PUBLIC`.
- Zero auto-submission of external police/judicial forms; human-in-the-loop (HITL) required on all restricted/internal operational tools.
