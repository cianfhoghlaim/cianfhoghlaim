# Spec Delta

## Purpose

Defines the zero-egress physics-guided X-ray synthesis, macro-topological smartphone anomaly verification, royalty-free dataset IP quarantine, HMGCC/GCHQ open-source compliance handover adapters, dual-mode air-gapped Bonneagar deployment stacks, and Stage 1 / Stage 2 12-week TRL advancement governance for the HMGCC Co-Creation Counterfeit Phone Finder capability.

## ADDED Requirements

### Requirement: Physics-Guided X-Ray Synthesis and Royalty-Free Dataset Provenance Gate

The system SHALL synthesize multi-energy smartphone X-ray projections using polychromatic Beer-Lambert material attenuation from permissive parametric ECAD/CAD geometries, mutate macro-topological counterfeit and covert implant signatures (`>= 1.5 mm` freight-scanner regime), and enforce a fail-closed provenance gate excluding non-deliverable academic datasets from HMGCC handover archives.

#### Scenario: Beer-Lambert attenuation monotonicity and macro-implant ground-truth generation

- **WHEN** `physics_xray_synth` and `threat_mutator` generate a golden smartphone baseline cohort and mutated threat cohorts across RF BLE/Wi-Fi transceiver taps, optical LED/laser exfiltration emitters, counterfeit/shifted battery BMS or security silicon footprints, and reworked BGA/interposer shims
- **THEN** transmitted X-ray intensity SHALL decrease monotonically with increasing material thickness and effective atomic number ($Z_{\text{eff}}$) across simulated energy bins
- **AND** every generated sample SHALL carry exact pixel bounding-box masks, topological component node annotations, `deliverable_to_hmgcc = True`, and `license_tier = "generated_royalty_free"`

#### Scenario: Non-deliverable academic benchmark assets are blocked from HMGCC handover export

- **WHEN** a dataset export or Bailo Data Card bundler encounters any record tagged `deliverable_to_hmgcc = False` or `license_tier == "benchmark_only"` (such as `CC BY-NC` or research-only academic baggage X-ray corpora)
- **THEN** the exporter SHALL reject inclusion of that asset in the Cranfield/HMGCC royalty-free handover bundle and raise an explicit provenance violation error
- **AND** only `permissive_royalty_free` (`CC BY 4.0`, `CC0`, `BSD-3-Clause`) and `generated_royalty_free` records SHALL pass into the deliverable training archive

### Requirement: Macro-Topological X-Ray Verification and Fail-Closed Air-Gapped Inference

The system SHALL verify observed smartphone radiographs against golden reference sub-assembly topologies across supported raster and lossless security formats (`.HIF`, `.JPEG`, `.TIFF`, `.BMP`, and 3D CT `.DCS` / array inputs), output calibrated confidence scores alongside visual heatmap/overlay and textual explanations, and enforce zero public cloud egress under `ClearanceScope.INTERNAL` and `ClearanceScope.RESTRICTED`.

#### Scenario: Macro-topological verifier flags counterfeit and covert hardware anomalies with visual and textual attribution

- **WHEN** an input smartphone radiograph containing a macro-structural discrepancy (battery/PCB silhouette shift, dummy camera void, high-Z ballast plate, side-rail optical emitter, or parasitic RF implant) is evaluated against the reference model library
- **THEN** `topological_verifier` SHALL return a typed `XRayInspectionVerdict` containing predicted make/model, calibrated confidence score in `[0.0, 1.0]`, structural residual heatmap coordinates, and divergent component bounding boxes
- **AND** the verdict SHALL include a plain-English discrepancy summary suitable for customs officer ("Evelyn Rogers") and technical lead ("TJ") triage without requiring sub-millimetre IC or SMD resistor inspection

#### Scenario: Air-gapped Zone-B inference blocks cloud endpoints and degrades gracefully offline

- **WHEN** `airgap_inference` executes under `ClearanceScope.INTERNAL` or `ClearanceScope.RESTRICTED`
- **THEN** any attempt to invoke a non-loopback public cloud LLM endpoint (including Google AI Studio, Vertex AI, OpenAI, or MiniMax) SHALL fail closed immediately
- **AND** multimodal explanation synthesis SHALL route exclusively to local Tier-3 Unsloth Gemma 4 (`http://127.0.0.1:8888/v1`) or fall back deterministically to structured topological report generation when `:8888` is unreachable

### Requirement: Six-Pillar HMGCC and UKIC Open-Source Ecosystem Compliance Handover

The system SHALL emit schema-valid handover artefacts for HMGCC, GCHQ, and UKIC open-source platforms — **Bailo**, **Gaffer**, **Stroom**, **CyberChef**, **Device-Security-Guidance-Configuration-Packs**, and **UKIC `ic-ui-kit`** — while preserving human-in-the-loop (`requires_hitl_confirmation = True`) analyst oversight.

#### Scenario: End-to-end PoC run exports Bailo, Gaffer, Stroom, CyberChef, and Device Security artefacts

- **WHEN** `run_hmgcc_poc_demo.py` executes against a caller-supplied `--output-dir` or gitignored `/Users/cianmacandeisigh/dev/stedding/hmgcc_poc_artifacts/`
- **THEN** `hmgcc_integrations` SHALL write valid Bailo v2 Model Card and Data Card JSON documents, Gaffer `uk.gov.gchq.gaffer.data.element.Entity` and `Edge` topology JSON elements, Stroom `OFFICIAL` `event-logging` JSONL records, a CyberChef deterministic inspection recipe JSON with `requires_hitl_confirmation = True`, and an NCSC/HMGCC Device-Security-Guidance air-gap/wired-interconnect compliance report
- **AND** zero runtime JSON or image artefacts SHALL be written into git-tracked repository directories

#### Scenario: IC-UI-Kit Marimo analyst workbench renders OFFICIAL banner and passes reactive DAG check

- **WHEN** `marimo check notebooks/hmgcc_cocreation_poc_workbench.py` is executed
- **THEN** the notebook SHALL pass static cell-graph validation with zero duplicate variable definitions
- **AND** the UI SHALL present an `OFFICIAL` UK Government Security Classifications banner, UKIC `ic-ui-kit` typography/colour tokens, interactive implant mutation inspection, Gaffer graph preview, Bailo compliance card view, and `deliverable_to_hmgcc` IP licence boundary table

### Requirement: Dual-Mode Sovereign Enclave and Air-Gapped Bonneagar Stack Hygiene

The system SHALL maintain 6-file `GOLD_STANDARD` Bonneagar stacks for `bailo`, `gaffer`, and `hmgcc-poc` using Locket `tmpfs` secret injection and flat Pangolin blueprint placeholders, and SHALL provide an `internal: true` air-gapped Compose override (`compose.airgap.yaml`) for zero-internet wired HMGCC premises deployment.

#### Scenario: Stack and blueprint validators pass on bailo, gaffer, and hmgcc-poc

- **WHEN** `preflight-blueprint.py` and `stack-doctor.sh` validate `bonneagar/stacks/bailo/`, `bonneagar/stacks/gaffer/`, and `bonneagar/stacks/hmgcc-poc/`
- **THEN** every stack SHALL contain `compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, and `.env.example` with zero plaintext secrets and zero nested `${A:-${B}}` variable expansions
- **AND** `bonneagar/stacks/hmgcc-poc/compose.airgap.yaml` SHALL isolate all PoC workbench, local Gemma 4 `:8888` upstream, and Bailo/Gaffer/Stroom telemetry containers on an `internal: true` Docker network with zero external egress

### Requirement: Stage 1 and Stage 2 Bid Governance, ADR-004 Option C Carve-Out, and 12-Week TRL Progression

The system SHALL maintain complete, submission-ready Stage 1 (14 January 2027, 1-page/1-slide cap) and Stage 2 (4 February 2027, 6-page/6-slide cap, £60,000 ex-VAT cap) bid specifications, ADR-004 Option C `Apache-2.0` deliverable carve-out documentation, and a traceable 12-week conversion plan advancing the Condensed PoC (`current_trl = 4`) to `TRL 5` (mandatory floor) and `TRL 6` (committed 12-week prototype) toward `target_trl = 7`.

#### Scenario: Bid package enforces HMGCC competition constraints and valid internal cross-links

- **WHEN** `sruth/cianchosaint/docs/hmgcc-cocreation/` and `openspec/changes/2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1/` are audited by `openspec validate --strict` and markdown link verification
- **THEN** `STAGE1-JAN14-PITCH.md` and `STAGE2-12-WEEK-SPECIFICATION.md` SHALL match every verbatim competition date, page/slide limit, £60,000 ex-VAT budget ceiling, 6 essential + 3 desirable technical requirements, Cranfield University royalty-free dataset handover clause, wired/on-premises air-gap constraint, and Cyber Essentials / CE+ posture
- **AND** `IP-LICENSING-AND-TRL-EVIDENCE.md` SHALL document the ADR-004 Option C surgical `Apache-2.0` deliverable boundary alongside the UKRI/STFC TRL 4 → TRL 7 evidence matrix with zero broken relative markdown links and zero raw `stedding/` files staged in Git
