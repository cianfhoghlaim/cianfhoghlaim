# Tasks: 2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1

## 1. Corpus Synthesis & Códeolas Upstream Tracking

- [x] 1.1 Extract verbatim dates, £60,000 ex-VAT budget rules, Stage 1 (1-page/1-slide, 14 Jan 2027) & Stage 2 (6-page/6-slide, 4 Feb 2027) caps, TRL 5 floor, essential/desirable criteria, and Cranfield University IP clauses locally from the 4 official HMGCC Co-Creation PDFs (`78b7c162`, `4b8684bb`, `2df27754`, `a176bba9`) with zero cloud egress.
- [x] 1.2 Author the 5 structured reference syntheses under `sruth/cianchosaint/docs/hmgcc-cocreation/corpus/` (`00-INDEX-AND-CROSS-CHALLENGE-MATRIX.md`, `01-OFFICIAL-CHALLENGE-BRIEFS.md`, `02-COUNTERFEIT-PHONE-XRAY-AND-INDUSTRIAL-DATA.md`, `03-AI-PIPELINE-AND-OPEN-SOURCE-MODELS.md`, `04-HMGCC-OSS-AND-INFRA-TOOLING.md`) covering all 11 PDFs, UKRI/STFC TRL definitions, and the 6 HMGCC/GCHQ/UKIC OSS repositories.
- [x] 1.3 Register the HMGCC/GCHQ/UKIC OSS repositories and public HMGCC Co-Creation challenge sources in `packages/codeolas/catalog/hmgcc_cocreation.yaml`.

## 2. Condensed PoC Physics & Macro-Topological X-Ray Verification Engine

- [x] 2.1 Author typed BAML schemas and functions in `baml_src/sruth/cianchosaint/processing/hmgcc_hardware_forensics.baml` (`HardwareComponentNode`, `CovertImplantFinding`, `XRayInspectionVerdict`, `DatasetProvenanceAttestation`, `TwelveWeekReadinessScorecard`) passing `baml-cli` validation.
- [x] 2.2 Implement Beer-Lambert polychromatic X-ray attenuation synthesis (`physics_xray_synth.py`) and procedural macro-threat mutation (`threat_mutator.py`) across 4 counterfeit/implant classes (BLE/Wi-Fi RF tap, optical LED/laser exfiltration emitter, counterfeit/shifted battery BMS & security silicon footprint, reworked BGA/interposer shim) in `sruth/cianchosaint/meaisinfhoghlaim/hmgcc_poc/` tagged `deliverable_to_hmgcc=True` (`generated_royalty_free`).
- [x] 2.3 Implement `topological_verifier.py` (multi-scale registration, structural residual maps, sub-assembly adjacency-graph topological diffing, calibrated confidence, and explainable bounding boxes) and `airgap_inference.py` (`ClearanceScope.INTERNAL`/`RESTRICTED` zero-cloud-egress local Unsloth Gemma 4 `:8888` wrapper with deterministic offline fallback).
- [x] 2.4 Validate physics monotonicity, IP provenance gating, precision/recall across all 4 mutation classes, and fail-closed air-gap cloud blocking in `sruth/cianchosaint/tests/hmgcc_poc/`.

## 3. HMGCC OSS Ecosystem Bridge, DLT Ontology & CocoIndex 1.4 Flows

- [x] 3.1 Implement schema-faithful adapters for **Bailo** (v2 Model & Data Cards), **Gaffer** (`Entity` & `Edge` PCB/supply-chain topology JSON), **Stroom** (`OFFICIAL` `event-logging` JSONL audit emitter), **CyberChef** (deterministic payload inspection recipes with `requires_hitl_confirmation=True`), and **NCSC/HMGCC Device-Security-Guidance** (offline/wired workstation compliance check) in `sruth/cianchosaint/agents/cianchosaint/tools/hmgcc_integrations.py`.
- [x] 3.2 Enrich `sruth/cianchosaint/dlt_sources/hardware_forensics/hmgcc_counterfeit_phone_ontology.py`, add `hmgcc_cocreation_challenges.py`, and upgrade `dlt_sources/british_isles/hmgcc/` + `cocoindex_flows/british_isles/hmgcc/flows.py` (CocoIndex 1.4 conventions) with zero new `scripts/lint_license.py` violations.
- [x] 3.3 Pass unit and regression tests in `sruth/cianchosaint/tests/test_hmgcc_oss_integrations.py`, `test_statutory_and_h3_guardrails.py`, and `tests/agents/test_security_rbac_hitl.py`.

## 4. Sovereign Enclave & Air-Gapped Bonneagar Stacks

- [x] 4.1 Upgrade `bonneagar/stacks/bailo/` and `bonneagar/stacks/gaffer/` to strict 6-file `GOLD_STANDARD` hygiene (Locket `tmpfs` secrets, healthchecks, non-root hardening, flat `${PANGOLIN_SITE_NICE_ID:-...}` blueprint placeholders).
- [x] 4.2 Author `bonneagar/stacks/hmgcc-poc/` (6-file `GOLD_STANDARD` Komodo v2 + Pangolin EE private enclave stack + `compose.airgap.yaml` `internal: true` zero-egress wired HMGCC evaluation topology + stack `README.md`) and validate all 3 stacks with `preflight-blueprint.py` / `stack-doctor.sh`.

## 5. IC-UI-Kit Marimo Analyst Workbench & Reproducible Benchmark Runner

- [x] 5.1 Implement `sruth/cianchosaint/scripts/run_hmgcc_poc_demo.py` generating deterministic empirical benchmarks, Bailo/Gaffer/Stroom/CyberChef/Device-Security handover bundles, and the 12-week TRL 4 → TRL 6 readiness scorecard strictly into gitignored `/Users/cianmacandeisigh/dev/stedding/hmgcc_poc_artifacts/` (or caller `--output-dir`).
- [x] 5.2 Build the UKIC `ic-ui-kit`-styled reactive Marimo workbench `notebooks/hmgcc_cocreation_poc_workbench.py` passing `marimo check` and `sruth/cianchosaint/tests/test_hmgcc_poc_workbench.py`.

## 6. Jan 14 Stage 1 Pitch, Feb 4 Stage 2 12-Week Specification & OpenSpec Validation

- [x] 6.1 Author `sruth/cianchosaint/docs/hmgcc-cocreation/README.md` (executive index and Condensed PoC → 12-week contract deliverable conversion checklist) and `STAGE1-JAN14-PITCH.md` (1-page executive Desirability pitch + 1-slide visual blueprint incorporating empirical PoC metrics).
- [x] 6.2 Author `STAGE2-12-WEEK-SPECIFICATION.md` (6-page budgeted Feasibility/Desirability/Viability/Budget proposal + W1–W12 engineering work packages, Gantt milestones, £60,000 ex-VAT breakdown, hardware BOM, wired air-gap & Cyber Essentials / CE+ posture), `ARCHITECTURE-AND-OSS-INTEGRATION.md`, and `IP-LICENSING-AND-TRL-EVIDENCE.md` (ADR-004 Option C carve-out + dataset licence firewall + UKRI/STFC TRL evidence matrix).
- [x] 6.3 Pass `openspec validate 2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1 --strict`, verify zero broken markdown links under `sruth/cianchosaint/docs/hmgcc-cocreation/`, and verify clean `git status` with zero `stedding/` or `leabharlann/` files staged.
