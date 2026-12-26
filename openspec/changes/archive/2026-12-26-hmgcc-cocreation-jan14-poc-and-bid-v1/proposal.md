# Proposal: HMGCC Co-Creation Jan 14 Counterfeit Phone Finder Condensed PoC, OSS Ecosystem Bridge & 12-Week Delivery Specification v1

- **Change ID:** `2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1`
- **Realm / Flow:** `sruth/cianchosaint` + `baml_src/sruth/cianchosaint` + `dlt_sources/british_isles/hmgcc` + `cocoindex_flows/british_isles/hmgcc` + `bonneagar/stacks/{bailo,gaffer,hmgcc-poc}` + `notebooks/`
- **Created:** `2026-12-26`
- **Competition Target:** HMGCC Co-Creation — *Challenge: Counterfeit phone finder* (`78b7c162_723371b5_1796036144.pdf`, OFFICIAL; Stage 1 due **Thursday 14 January 2027**, Stage 2 due **Thursday 4 February 2027**, £60,000 ex-VAT cap, 12-week delivery via Cranfield University)
- **TRL Posture (UKRI / STFC 9-Level Scale):** `current_trl = 4` (*technology basic validation in a laboratory environment* — deterministic offline Condensed PoC validated in repo) → **12-Week Contract Gate: `TRL 5` minimum / `TRL 6` committed demonstrator** → `target_trl = 7` (*technology prototype demonstration in an operational environment* — post-Phase-1 UK freight-hub trial); `osint_ceiling_enforced: true`, `licence_posture: "BUSL-1.1 v2 (British-Isles-only) with ADR-004 Option C Apache-2.0 / royalty-free HMGCC deliverable carve-out"`, `analyst_review_required: true`.

## Why

HMGCC Co-Creation (in partnership with Dstl and commercial collaborator Cranfield University) has opened the **Counterfeit phone finder** challenge (Stage 1 window: **7 December 2026 – 14 January 2027**; Stage 2 window: **22 January 2027 – 4 February 2027**; Pitch Day in Milton Keynes: **2 March 2027**; Target Kick-off: **19 March 2027**; £60,000 ex-VAT fixed/firm budget across 12 weeks / 3 × 4-week Agile sprints). High-throughput mail sorting facilities and border freight hubs routinely scan parcels using 2D multi-energy and 3D CT X-ray tunnels, yet lack automated, on-premises tools to classify mobile phone makes/models (`>= 6` essential across `>= 3` OEMs; `12` desirable across `>= 4` OEMs at `> 80%` independent validation accuracy), explain macro-component discrepancies visually and textually, and flag counterfeit devices or covert hardware modifications without relying on public cloud connectivity.

Winning Stage 1 (a strict **1-page or 1-slide** Desirability pitch) and Stage 2 (a strict **6-page or 6-slide** Feasibility, Desirability, Viability, and Budget proposal) requires solving three interlocking engineering and legal problems upfront with a working **Condensed Proof-of-Concept (PoC)** before 14 January 2027:

1. **The Academic X-Ray Licensing Trap vs. Royalty-Free Dataset Handover**: Nearly all large academic baggage X-ray benchmarks (`HiXray`, `LDXray`, `PIDray`, `SIXray`, `Glimpse Battery CT`) carry `CC BY-NC` or `Research-Only` restrictions that conflict with HMGCC Co-Creation's mandatory requirement to hand over the training dataset in an open format under a **royalty-free licence for internal government use** while encouraging dual-use commercial exploitation. We must enforce a fail-closed provenance gate (`deliverable_to_hmgcc=True` vs `False`) pairing permissive real scans (`COMPASS-XP` CC BY 4.0, `FICS PCB X-ray` CC BY 4.0) with physics-guided procedural X-ray synthesis (`gVirtualXRay` BSD-3-Clause / Beer-Lambert attenuation from OEM dimensional specs, post-180-day FCC Internal Photos, and Fairphone schematics).
2. **Freight-Scanner Physics Alignment & Zero-Egress On-Premises Execution**: Routine parcel tunnels (0.5–2.0 mm spatial/voxel pitch; Smiths `.HIF` lossless 12-bit dual-energy and NEMA DICOS `.DCS` 3D CT alongside `.TIFF`, `.BMP`, `.JPEG`) cannot resolve silicon-level Trojans or discrete 0201 SMD passives (explicitly excluded by HMGCC), but clearly resolve macro-topological anomalies (1.5–96.5 mm): dummy camera voids, steel ballast plates, missing MagSafe rings, generic pouch cells, 5–6.35 mm side-rail IR spy optics, ~12 mm implanted USB-C/Lightning connectors, RF BLE/Wi-Fi taps, and 25–33 kHz ultrasonic LC jammer coils. Furthermore, runtime inference at sponsor handover must execute **100% on-premises with zero public cloud egress** on commodity Ubuntu/Windows 11/vSphere GPU workstations.
3. **Native Integration with HMGCC / GCHQ / UKIC Open-Source Standards**: Adopting HMGCC and GCHQ's own open-source ecosystem — **Bailo** (Apache-2.0 ML compliance model/data cards), **Gaffer** (Apache-2.0 PCB topology and supply-chain graph elements), **Stroom** (Apache-2.0 OFFICIAL `event-logging` audit streams), **CyberChef** (Apache-2.0 deterministic payload recipes), **Device-Security-Guidance-Configuration-Packs** (Apache-2.0 wired/air-gapped workstation compliance), and **UKIC `ic-ui-kit`** (MIT/OGLv3 Intelligence Community Design System) — eliminates sponsor integration friction and anchors our 12-week TRL 4 → TRL 5/6 delivery plan in empirically measured Day-0 PoC artefacts.

## What Changes

1. **Condensed PoC Physics & Macro-Topological X-Ray Verification Engine (`sruth/cianchosaint/meaisinfhoghlaim/hmgcc_poc/` + BAML)**:
   - Implement polychromatic Beer-Lambert X-ray attenuation synthesis (`physics_xray_synth.py`), procedural threat mutation across 4 macro-anomaly/implant classes (`threat_mutator.py`), multi-scale registration and adjacency-graph topological diffing with calibrated confidence and bounding-box heatmaps (`topological_verifier.py`), and `ClearanceScope` (`INTERNAL`/`RESTRICTED`) zero-cloud-egress local Unsloth Gemma 4 (`:8888`) + deterministic offline report synthesis (`airgap_inference.py`).
   - Author typed BAML contracts in `baml_src/sruth/cianchosaint/processing/hmgcc_hardware_forensics.baml` (`HardwareComponentNode`, `CovertImplantFinding`, `XRayInspectionVerdict`, `DatasetProvenanceAttestation`, `TwelveWeekReadinessScorecard`).
2. **HMGCC / GCHQ Open-Source Ecosystem Bridge & Lakehouse Pipelines**:
   - Implement 5 typed HMGCC OSS adapters in `sruth/cianchosaint/agents/cianchosaint/tools/hmgcc_integrations.py` (Bailo v2 Model/Data Cards, Gaffer Entity/Edge JSON elements, Stroom OFFICIAL `event-logging` JSONL emitter, CyberChef HITL-gated inspection recipes, and NCSC/HMGCC Device-Security-Guidance air-gap/wired-peripheral compliance evaluator).
   - Upgrade `sruth/cianchosaint/dlt_sources/hardware_forensics/`, `dlt_sources/british_isles/hmgcc/`, and `cocoindex_flows/british_isles/hmgcc/flows.py` (CocoIndex 1.4 incremental hybrid indexing) while preserving 100% `osint_allowlist.yaml` compliance (`scripts/lint_license.py`).
   - Catalog all 11 HMGCC corpus PDFs, UKRI/STFC TRL definitions, and 6 HMGCC/UKIC OSS repositories in `sruth/cianchosaint/docs/hmgcc-cocreation/corpus/` and `packages/codeolas/catalog/hmgcc_cocreation.yaml`.
3. **Sovereign Enclave & Air-Gapped Bonneagar Stacks + IC-UI-Kit Workbench**:
   - Upgrade `bonneagar/stacks/bailo/` and `bonneagar/stacks/gaffer/` to strict 6-file `GOLD_STANDARD` compliance with Locket `tmpfs` secret injection and flat Pangolin site placeholders.
   - Add `bonneagar/stacks/hmgcc-poc/` (6-file `GOLD_STANDARD` sovereign Komodo v2 + Pangolin EE private enclave + `compose.airgap.yaml` `internal: true` zero-egress wired evaluation stack).
   - Deliver the deterministic benchmark CLI (`sruth/cianchosaint/scripts/run_hmgcc_poc_demo.py`, writing runtime artefacts strictly to gitignored `stedding/hmgcc_poc_artifacts/` or `--output-dir`) and the UKIC `ic-ui-kit`-styled reactive Marimo analyst workbench (`notebooks/hmgcc_cocreation_poc_workbench.py`).
4. **Complete Jan 14 Stage 1 Pitch, Feb 4 Stage 2 12-Week Specification & ADR-004 Option C Governance Package**:
   - Author the 5 submission-ready bid and governance specifications under `sruth/cianchosaint/docs/hmgcc-cocreation/`: `README.md`, `STAGE1-JAN14-PITCH.md` (1-page pitch + 1-slide blueprint), `STAGE2-12-WEEK-SPECIFICATION.md` (6-page budgeted proposal + W1–W12 engineering specification), `ARCHITECTURE-AND-OSS-INTEGRATION.md`, and `IP-LICENSING-AND-TRL-EVIDENCE.md`.

## Capabilities

### New Capabilities
- `hmgcc-cocreation-poc-and-bid`: Air-gapped physics-guided synthetic X-ray threat mutation, macro-topological smartphone verification, HMGCC/GCHQ open-source ecosystem compliance exports (Bailo, Gaffer, Stroom, CyberChef, Device Security Guidance, IC UI Kit), sovereign/air-gap Bonneagar stacks, royalty-free dataset provenance enforcement, and Stage 1 / Stage 2 12-week TRL 4 → TRL 6 delivery governance.

### Modified Capabilities

## Impact

- **Python & BAML (`sruth/cianchosaint/`, `baml_src/`, `dlt_sources/`, `cocoindex_flows/`)**: Adds isolated `hmgcc_poc` physics/verification engine, `hmgcc_hardware_forensics.baml`, `hmgcc_integrations.py`, enriched HMGCC hardware forensics & Co-Creation DLT resources, and CocoIndex 1.4 flows with zero cross-`sruth` imports.
- **Infrastructure (`bonneagar/stacks/`)**: Hardens `bailo` and `gaffer` stacks and introduces `hmgcc-poc` with dual sovereign-enclave and air-gapped (`internal: true`) Compose topologies.
- **Analyst Surface & Docs (`notebooks/`, `sruth/cianchosaint/docs/hmgcc-cocreation/`, `packages/codeolas/`)**: Adds `hmgcc_cocreation_poc_workbench.py`, corpus syntheses, Códeolas source tracking, and complete Jan 14 / Feb 4 bid documentation.

## Dependencies

`Blocked by: none`
`Blocked by (soft): epic-07-sruth-cianchosaint-osint-and-bipp-v2`
`Affected repos: cianfhoghlaim`
