# Design: HMGCC Co-Creation Counterfeit Phone Finder Condensed PoC & 12-Week Architecture

## Context

HMGCC Co-Creation's **Counterfeit phone finder** challenge (`78b7c162_723371b5_1796036144.pdf`, OFFICIAL) funds a 12-week, £60,000 (ex-VAT) prototype via Cranfield University to reach at least **TRL 5** (*technology basic validation in a relevant environment*) starting **19 March 2027**, gated by a **1-page/1-slide Stage 1 Desirability submission on 14 January 2027** and a **6-page/6-slide Stage 2 full submission on 4 February 2027**.

Three domain realities shape every design decision in this change:
1. **Scanner Physics Regime**: Mail and freight screening tunnels (e.g., Smiths Detection HI-SCAN 6040aTiX/6040C outputting lossless 12-bit dual-energy `.HIF` files, and volumetric 3D CT systems outputting NEMA IIC 1 v04-2023 `.DCS` DICOS volumes alongside `.TIFF`, `.BMP`, `.JPEG`) operate at **0.5–2.0 mm spatial/voxel pitch** (39–41 AWG / 0.07–0.09 mm bare copper wire limit). HMGCC explicitly places discrete integrated circuits, capacitors, and resistors out of scope, focusing instead on macro-assemblies (batteries, PCBs, camera modules, RF shield cans, charging coils, antennas) and counterfeit or covert physical modifications (`1.5–96.5 mm`).
2. **Dataset Licensing & Dual-Use Commercial Clauses**: Under HMGCC Co-Creation / Cranfield terms, project IP belongs exclusively to the solution provider while granting the Authority a non-exclusive, royalty-free internal-use licence over both the **software prototype and the handed-over open-format training dataset**. Repackaging `CC BY-NC` or `Research-Only` baggage benchmarks (`HiXray`, `LDXray`, `PIDray`, `SIXray`, `Glimpse`) into the handed-over training archive would violate copyright.
3. **Cloud-to-Air-Gap Deployment Boundary**: HMGCC permits cloud resources during R&D algorithm development, but mandates **on-premises execution with zero public cloud access** at sponsor handover, aligned with HMGCC house preferences established across sibling Co-Creation briefs (`4b8684bb` / `2df27754` 114-Q&A and `a176bba9`): self-contained offline Linux/Windows/vSphere deployment, wired peripherals (no Bluetooth/Wi-Fi runtime dependency), open-weights local inference, calibrated uncertainty, and Cyber Essentials / CE+ posture.

## Goals / Non-Goals

**Goals:**
- Deliver a deterministic, `<5 s` offline **Condensed PoC** today (`TRL 4`) proving polychromatic Beer-Lambert synthetic X-ray generation, procedural macro-threat mutation across 4 physical counterfeit/implant classes, macro-topological graph verification with visual heatmaps + calibrated confidence scores, and fail-closed zero-cloud-egress local inference.
- Enforce programmatic dataset IP quarantine (`deliverable_to_hmgcc=True` vs `False`) and document the **ADR-004 Option C** `Apache-2.0` / royalty-free contract deliverable carve-out cleanly separated from the `BUSL-1.1-v2-cianchosaint` core monorepo.
- Emit schema-valid artefacts for all 6 HMGCC/GCHQ/UKIC open-source standards (**Bailo**, **Gaffer**, **Stroom**, **CyberChef**, **Device-Security-Guidance**, **UKIC `ic-ui-kit`**) and package both a sovereign Komodo v2 + Pangolin EE stack and an `internal: true` air-gapped Docker Compose bundle (`bonneagar/stacks/hmgcc-poc/`).
- Produce submission-ready Stage 1 (Jan 14, 1-page + 1-slide) and Stage 2 (Feb 4, 6-page budgeted + W1–W12 specification) bid documents mapping every Condensed PoC module directly to its 12-week TRL 5/6 contract deliverable.

**Non-Goals:**
- Sub-millimetre die/silicon-Trojan delayering or discrete 0201 resistor/capacitor verification (explicitly excluded by HMGCC `78b7c162` Page 4 "Not required").
- Bundling any `CC BY-NC`, `CC BY-NC-SA` (e.g., raw iFixit images, Glimpse CT, Bria FIBO non-commercial outputs), or proprietary showcase data (Lumafield) into `deliverable_to_hmgcc=True` export archives.
- Modifying or committing any files inside `/Users/cianmacandeisigh/dev/stedding/` or `/Users/cianmacandeisigh/dev/leabharlann/`, or introducing cross-`sruth` Python imports.

## Decisions

### Decision 1: Physics-Guided Procedural CAD-to-X-Ray Synthesis (`Beer-Lambert` / `gVirtualXRay`)
- **Choice**: Model smartphone assemblies parametrically as layered material thicknesses ($Z_{\text{eff}}$, density $\rho$, mass attenuation $\mu(E, Z)$) across polychromatic X-ray energy bins ($I(x,y) = \sum_E S(E) \exp(-\sum_k \mu_k(E) \cdot t_k(x,y))$) in our Condensed PoC (`physics_xray_synth.py`), scaling in Weeks 1–6 to GPU-accelerated 3D `.STL` mesh forward-projection via **`gVirtualXRay` (`gVXR` / `SimpleGVXR`, BSD-3-Clause)** + **`TIGRE` / `ASTRA`** cone-beam CT reconstruction seeded from official OEM dimensional drawings, post-180-day US FCC Internal Photos (47 CFR § 0.457 / KDB 726920 D01), and Fairphone open PCB schematics, calibrated against permissive real X-ray scans (**`COMPASS-XP`** CC BY 4.0 and **`FICS PCB X-ray`** CC BY 4.0).
- **Alternatives Considered**: (a) Training directly on `HiXray` / `PIDray` (`CC BY-NC` — legally non-deliverable to HMGCC); (b) Generative diffusion synthesis via Bria FIBO (base non-commercial licence restriction and lacks physical Beer-Lambert thickness invariance).
- **Rationale**: Solves HMGCC Essential Requirements #2 (royalty-free dataset with synthetic renderings) and #6 (add a 13th+ phone model in `<2 hours` from an FCC/CAD template without manual X-ray warehouse curation).

### Decision 2: Two-Stage Macro-Topological Graph Verification + Tier-3 Local Gemma 4 Explainability
- **Choice**: Combine deterministic multi-scale registration, structural residual extraction, and sub-assembly adjacency-graph topological diffing (`topological_verifier.py`) with local open-weight multimodal reasoning via **Google Gemma 4 (`26B-A4B MoE` / `E4B`, Apache-2.0)** served through Unsloth Studio (`http://127.0.0.1:8888/v1`) and typed via BAML (`hmgcc_hardware_forensics.baml`), falling back deterministically when `:8888` is offline.
- **Rationale**: Pure black-box CNN classifiers fail under batch/factory variance (e.g., regional SIM vs eSIM-only SKUs, multi-sourced battery cells, or shared Huaqin/Wingtech ODM boards). Explicit topological graph comparison whitelists known SKU tolerances while pinpointing macro anomalies (1.5–96.5 mm: BLE/Wi-Fi RF taps, side-rail IR LED/laser emitters, shifted battery/BMS/ballast plates, BGA/interposer shims) with calibrated confidence scores, component-overlay heatmaps, and plain-English textual explanations.

### Decision 3: Native Six-Pillar HMGCC / GCHQ / UKIC Open-Source Handover Contract
- **Choice**: Wire direct adapters in `hmgcc_integrations.py` and UI styling in `notebooks/hmgcc_cocreation_poc_workbench.py` for all 6 HMGCC/GCHQ/UKIC OSS packages:
  1. **Bailo** (Apache-2.0): v2 Model Card & Data Card JSON attesting TRL, metrics, and `deliverable_to_hmgcc=True` licence lineage.
  2. **Gaffer** (Apache-2.0): `uk.gov.gchq.gaffer.data.element.Entity` & `Edge` JSON graphs encoding expected vs observed PCB sub-assembly topology and ODM supply-chain lineage.
  3. **Stroom** (Apache-2.0): `event-logging` compliant `OFFICIAL` JSONL audit logs capturing scan hash, confidence, and HITL operator disposition.
  4. **CyberChef** (Apache-2.0): Offline recipe bundles for deterministic inspection of binary `.HIF`/`.DCS` headers, TLV/EDID descriptors, and entropy anomalies (`requires_hitl_confirmation=True`).
  5. **Device-Security-Guidance-Configuration-Packs** (Apache-2.0): Automated air-gap & wired-interconnect compliance posture audit (no Wi-Fi/BLE runtime requirement, disk encryption, local audit sink).
  6. **UKIC `ic-ui-kit`** (MIT / OGLv3): Accessible Intelligence Community Design System visual hierarchy and `OFFICIAL` classification banner for the customs officer ("Evelyn Rogers") & technical lead ("TJ") workflow.

### Decision 4: Dual-Mode Bonneagar Topology & ADR-004 Option C Surgical Carve-Out
- **Choice**: Package `bonneagar/stacks/hmgcc-poc/` both as a 6-file `GOLD_STANDARD` sovereign enclave (Komodo v2 GitOps + Pangolin EE WireGuard private resource + Locket `tmpfs` Infisical secrets) for British Isles R&D and as a standalone `compose.airgap.yaml` (`internal: true` bridge network, zero external gateway, local LanceDB v2.2 Blob V2 + DuckLake volume) for offline HMGCC sponsor premises. Govern IP via **ADR-004 Option C**: `sruth/cianchosaint` core remains `BUSL-1.1-v2-cianchosaint`, while the standalone HMGCC prototype modules and synthetic training dataset are carved out under `Apache-2.0` / open royalty-free internal-use terms for Cranfield/HMGCC handover while retaining Supplier foreground IP ownership for dual-use commercial exploitation.

## Risks / Trade-offs

- **Proprietary Scanner `.HIF` Format Nuances** → *Mitigation*: Smiths Detection `.HIF` (12-bit 4,096-level dual-energy $Z_{\text{eff}}$) header variations across HI-SCAN generations are mitigated by submitting a pre-Jan-5 clarifying question to `cocreation@hmgcc.gov.uk` requesting sample `.HIF` test files/SDK specs for Sprint 1, while supporting standard `.TIFF` (16-bit lossless), `.BMP`, `.JPEG`, custom binary `.HIF` frame parsing, and open-source Rust `dicos.rs` (`.DCS` NEMA DICOS 3D CT) out of the box.
- **Synthetic-to-Real Domain Shift (`Sim2Real`)** → *Mitigation*: Calibrate `gVirtualXRay` polychromatic spectra (140–160 kVp), Poisson/Gaussian detector noise, and conveyor motion blur against real permissive dual-energy radiographs (`COMPASS-XP` and `FICS PCB X-ray`), reserving £4,500 of the £60,000 budget for physical handset/clone test specimens scanned with sponsor/partner X-ray facilities in Sprint 2.
- **ODM Board Re-Badging Ambiguity** → *Mitigation*: Budget Android handsets sharing Huaqin/Wingtech/Longcheer ODM PCBs are disambiguated by matching X-ray hardware platform family against the declared parcel manifest make/model and flagging manifest-vs-board mismatches for customs officer inspection.
