# Architecture & HMGCC Open-Source Integration Blueprint

> **Challenge:** HMGCC Co-Creation — *Counterfeit phone finder* (`78b7c162_723371b5_1796036144.pdf`, OFFICIAL)  
> **Protective Marking Context:** Public bid & architecture specification aligned to UK Government Security Classifications **OFFICIAL** handling rules; zero classified or raw `stedding/` material embedded.  
> **OpenSpec Change:** [`2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1`](../../../../openspec/changes/archive/2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1/proposal.md)

---

## 1. End-to-End Two-Regime System Architecture

HMGCC Co-Creation explicitly permits using cloud and automated compute resources during R&D algorithm construction while mandating **100% on-premises execution without public cloud access** at sponsor handover (`78b7c162`, Page 4 Constraints). Our architecture enforces a clean physical and cryptographic separation between **Regime A (Pre-Deployment CAD-to-X-Ray Synthesis & Training Plane)** and **Regime B (Sponsor Premises Zero-Egress Freight-Triage Enclave)**:

```mermaid
flowchart TD
    subgraph RegimeA["Regime A: Royalty-Free CAD-to-X-Ray Synthesis & Model Onboarding"]
        CAD["Legitimate Hardware Priors<br/>Apple Accessory Guidelines · OEM Repair PDFs<br/>Fairphone PCB Schematics · Post-180d FCC Internal Photos"]
        RealPerm["Permissive Real X-Ray Corpora<br/>COMPASS-XP (CC BY 4.0) · FICS PCB X-Ray (CC BY 4.0)"]
        Synth["Physics-Guided X-Ray & Threat Mutator<br/>Beer-Lambert / gVirtualXRay (BSD-3-Clause) + TIGRE CT<br/>(physics_xray_synth.py + threat_mutator.py)"]
        Gate["Fail-Closed IP Provenance Gate<br/>deliverable_to_hmgcc == True<br/>(Blocks CC BY-NC HiXray / PIDray / Glimpse)"]
        CAD --> Synth
        RealPerm --> Synth
        Synth --> Gate
    end

    subgraph RegimeB["Regime B: On-Premises Air-Gapped Freight-Triage Enclave (internal: true)"]
        Ingest["Multi-Format Scanner Ingestion<br/>.HIF (Smiths 12-bit Zeff) · .DCS (NEMA DICOS 3D CT / dicos.rs)<br/>.TIFF (16-bit) · .BMP · .JPEG"]
        Topo["Macro-Topological X-Ray Verifier<br/>Multi-Scale Registration · Residual Heatmap<br/>Sub-Assembly Adjacency Graph Diffing (topological_verifier.py)"]
        VLM["Zero-Egress Local Explainability<br/>Unsloth Gemma 4 (26B-A4B / E4B, Apache-2.0, :8888)<br/>+ Pydantic v2 + HF Transformers hmgcc_hardware_forensics.py + Deterministic Fallback"]
        Lake["Embedded Multimodal Lakehouse<br/>DuckLake 1.0 + DuckDB 1.5 + LanceDB v2.2 (Blob V2)<br/>+ CocoIndex 1.4 Hybrid Vector/FTS RRF"]
        Ingest --> Topo
        Topo --> VLM
        Lake <--> Topo
    end

    subgraph OSS["Six-Pillar HMGCC / GCHQ / UKIC Open-Source Handover Layer"]
        UI["UKIC ic-ui-kit Analyst Workbench<br/>(Marimo PoC + TanStack Start / AG-UI / roxel 3D)"]
        Bailo["GCHQ Bailo v2<br/>Model & Data Cards"]
        Gaffer["GCHQ Gaffer v2<br/>Entity/Edge PCB & ODM Graph"]
        Stroom["GCHQ Stroom<br/>OFFICIAL event-logging JSONL"]
        Chef["GCHQ CyberChef<br/>HITL Binary/TLV Recipes"]
        DSG["NCSC / HMGCC Device Security<br/>Wired / Air-Gap Posture Audit"]
    end

    Gate ==>|"Open-Format Royalty-Free Dataset<br/>+ Open-Weight Golden Baselines"| Lake
    VLM --> UI
    VLM --> Bailo
    Topo --> Gaffer
    VLM --> Stroom
    Ingest --> Chef
    RegimeB --> DSG
```

---

## 2. Freight-Scanner Physics & Procedural Threat-Mutation Engine

### 2.1 Polychromatic Beer-Lambert Attenuation & Dual-Energy $Z_{\text{eff}}$ Modelling

Routine parcel and mail sorting tunnels (such as Smiths Detection HI-SCAN 6040C / 6040aTiX dual-energy scanners and NEMA DICOS 3D cone-beam CT gantries) operate with 140–160 kVp tungsten-anode X-ray sources. Rather than treating X-ray images as ordinary RGB photographs, [`physics_xray_synth.py`](../../meaisinfhoghlaim/hmgcc_poc/physics_xray_synth.py) models polychromatic photon transmission through layered smartphone sub-assemblies:

$$I_c(x, y) = \sum_{E \in \mathcal{E}_c} S_c(E) \, \exp\!\left(-\sum_{m=1}^{M} \mu_m(E, Z_{\text{eff}, m}) \cdot t_m(x, y)\right) + \eta_{\text{Poisson}}(x,y) + \eta_{\text{Gaussian}}(x,y)$$

where $c \in \{\text{LE}, \text{HE}\}$ denotes Low-Energy (~60–80 kVp effective) and High-Energy (~140–160 kVp) dual-energy detector channels, $t_m(x, y)$ is the cumulative ray path thickness through material layer $m$ (FR-4 glass-epoxy PCB substrate, copper ground/trace planes, lithium-cobalt pouch cell or stainless-steel battery casing, Grade 5 titanium or 6061 aluminium chassis, tin-silver-copper BGA/shield-can solder, neodymium MagSafe magnet rings, or high-$Z$ steel ballast/implant anomalies), and $\mu_m(E, Z_{\text{eff}, m})$ combines photoelectric absorption ($\propto Z^4 / E^3$, dominant at low energy) and Compton scattering ($\propto \rho$, dominant at high energy). The dual-energy log-attenuation ratio $R = \ln(I_{0,\text{LE}}/I_{\text{LE}}) / \ln(I_{0,\text{HE}}/I_{\text{HE}})$ recovers material effective atomic number $Z_{\text{eff}}$ matching Smiths `.HIF` organic/inorganic/metal stripping.

In our 12-week contract execution (Weeks 1–6), the exact same parametric material model drives GPU-accelerated 3D polygon `.STL` forward-projection via **`gVirtualXRay` (`gVXR` / `SimpleGVXR`, BSD-3-Clause)** coupled with **`TIGRE` / `ASTRA Toolbox`** cone-beam CT volume reconstruction.

### 2.2 Resolution Physics Alignment: Why Macro-Topology Beats Micro-IC Inspection

A critical Feasibility differentiator (`78b7c162`, Page 4 & Page 6) is aligning detection granularity to real freight-scanner physics:

| Inspection Regime | Spatial / Voxel Pitch | Wire Detectability | Resolvable Smartphone Features | HMGCC Scope Status |
| :--- | :--- | :--- | :--- | :--- |
| **Laboratory Micro-CT** (e.g., 130 kV Nikon / Lumafield) | `0.015 – 0.035 mm` (`15–35 µm`) | `> 50 AWG` (`< 0.025 mm`) | 50–75 µm HDI traces, individual 0201 SMD capacitors/resistors, R-SIM bare silicon dies inside metal SIM cages | **Explicitly Out of Scope** (*"Not required: Assessment of individual electronic components such as integrated circuits, capacitors and resistors"*) |
| **High-Throughput Mail & Freight 2D Dual-Energy / 3D CT** (0.2–0.5 m/s belt) | `0.5 – 1.0 mm` (2D line-pair) / `0.98 – 1.5 mm` (3D CT voxel) | `39–41 AWG` (`0.07–0.09 mm` bare Cu; `30–36 AWG` under Al) | **Macro-assemblies (`1.5 – 96.5 mm`)**: battery geometry (`~46×91 mm`), PCB silhouette (`~57×96 mm`), shield cans, camera OIS/tetraprism stacks, MagSafe rings, steel ballast slabs, `5–6.35 mm` side-rail IR spy optics, `~12 mm` implanted USB plugs, RF BLE/Wi-Fi taps, `25–33 kHz` ultrasonic LC jammer coils | **Core Target Regime** (100% of our detector & topological graph capacity focused here) |

### 2.3 Procedural Threat-Mutation & Counterfeit Signature Taxonomy

[`threat_mutator.py`](../../meaisinfhoghlaim/hmgcc_poc/threat_mutator.py) and [`hmgcc_counterfeit_phone_ontology.py`](../../dlt_sources/hardware_forensics/hmgcc_counterfeit_phone_ontology.py) encode both commercial counterfeit manufacturing shortcuts and covert physical implants with exact pixel bounding boxes and topological graph diffs:

1. **Covert Miniature BLE/Wi-Fi RF Transceiver & Parasitic Trace Tap (`rf_miniature_ble_wifi_implant`)**: Unscheduled RF transceiver package + monopole/ceramic chip antenna + parasitic power/UART tap routed across keep-out zones or embedded inside a `~12.05 × 6.30 mm` USB-C/Lightning connector overmould (e.g., Hak5 O.MG-class cable/port implant).
2. **Covert Optical LED / Laser Exfiltration & Side-Rail IR Emitter (`optical_led_laser_implant`)**: `1/4-inch` (`6.35 mm`) IR-cut-removed CMOS pinhole camera flanked by three `5 mm` `850 nm` IR LEDs milled along the narrow side rail or hidden behind cosmetic bottom speaker grilles ("black-screen spy phone" / poker-analyzer modification), or unscheduled UV/collimated laser rangefinder diodes outside OEM Face ID TrueDepth / rear LiDAR coordinates.
3. **Counterfeit / Shifted Battery BMS, Security Silicon & Ballast Anomalies (`counterfeit_battery_bms_security_shift`)**: Generic rectangular Li-ion pouch cell crammed into an L-shaped or stainless-steel (iPhone 16 Pro) cavity with perimeter air voids; high-$Z$ featureless steel ballast plates glued inside plastic housings to fake authentic gram weight; missing radial MagSafe magnet rings; hollow radiolucent dummy camera barrels; or shifted security-silicon shield-can footprints (Google Titan M2 / Samsung Knox Vault / Apple Secure Enclave envelope mismatch).
4. **Reworked BGA / Inline Serialization-Spoofing Interposer & Ultrasonic Hardware (`reworked_bga_interposer_shim`)**: Localized $Z_{\text{eff}}$ thickness residual beneath board-to-board connector shield brackets (folded aftermarket "tag-on" battery/display serialization-spoofing flexes or malicious replacement display controller interposers per USENIX WOOT '17 / Security '25), plus physical **25–33 kHz ultrasonic microphone-jammer transducer arrays with wound-copper LC resonant boost coils** (contrasted against `< 20 kHz` software-only audio apps, which add zero physical hardware and leave zero X-ray trace).

### 2.4 Cross-Manufacturer Variance Whitelisting (Apple vs. Tier-1 Android vs. ODM)

To avoid false positives across production batches (`78b7c162`, Page 2 "The gap"), [`topological_verifier.py`](../../meaisinfhoghlaim/hmgcc_poc/topological_verifier.py) models three distinct supply-chain regimes:
- **Apple Vertical Integration**: Deterministic generational landmarks (planar → compact stacked HDI PCBs; L-shaped vs rectangular vs stainless-steel batteries; radial MagSafe ring on 12+; 5× tetraprism telephoto on 15 Pro Max / 16 Pro; Grade 5 titanium perimeter rail) with explicit SKU whitelisting for **regional physical SIM tray (UK/EU) vs. eSIM-only blank zone (US iPhone 14+)** and multi-sourced NAND/battery cell tolerances.
- **Tier-1 In-House Android (Samsung, Google Pixel, Fairphone)**: Full-width horizontal camera bar + Titan M2 shield topology (Pixel 6a–10 Pro), vertical linear camera stack + Knox Vault layout (Galaxy S24/S25/A55), and modular screw-mounted sub-assemblies verified directly against Fairphone 3/4/5/Gen 6 open schematics.
- **Android ODM Second-Degree Separation (Huaqin, Wingtech, Longcheer, CNCE, TINNO)**: Budget/mid-range handsets sharing licensed ODM reference boards are mapped to an **ODM Platform Equivalence Class** and cross-checked against the parcel's declared customs manifest make/model to catch deceptive re-badged grey-market shipments.

---

## 3. Macro-Topological Verifier, Zero-Egress Gemma 4 & Lakehouse Substrate

### 3.1 Multi-Format Scanner Ingestion (`.HIF`, `.DCS`, `.TIFF`, `.BMP`, `.JPEG`)

- **Standard Lossless & Raster Formats**: 8-bit/16-bit `.TIFF`, `.BMP`, and `.JPEG` decoded directly into normalized `[0, 1]` attenuation arrays without lossy re-compression.
- **Smiths Detection Heimann Image Format (`.HIF`)**: Preserves 12-bit (`4,096` grey-level) Low-Energy / High-Energy attenuation planes and `HI-MAT` $Z_{\text{eff}}$ material stripping channels rather than degrading to 8-bit VIEW:X / OTS-LINK JPEG screenshots.
- **NEMA DICOS 3D Volumetric CT (`.DCS`, NEMA IIC 1 v04-2023)**: Integrated via the open-source Rust **`dicos.rs`** toolkit (16-bit lossless JPEG-2000 / JPEG-LS / RLE volume parsing + **`roxel`** WebGPU 3D slice/volume rendering) so 3D freight CT slices project cleanly into canonical orthographic/multi-angle verification planes even under unfavourable parcel angles or partial clutter occlusion.

### 3.2 Two-Stage Topological Verification & Pydantic v2 + HF Transformers-Typed Local Gemma 4 Inference

1. **Stage A — Fast Deterministic Macro-Topological Verifier (`< 25 ms/scan` CPU, `< 5 ms` GPU)**:
   - Performs multi-scale affine/homography registration of the segmented handset silhouette into canonical model coordinates across the candidate reference library.
   - Computes $Z_{\text{eff}}$-weighted structural residual heatmaps $|\Delta \mu \cdot t|$ and extracts a spatial adjacency graph $G = (V, E)$ over macro sub-assemblies (`battery`, `main_pcb`, `shield_can_soc`, `camera_cluster`, `charging_coil_magsafe`, `antenna_coax`, `usb_port_assembly`, `perimeter_rail`).
   - Scores graph edit distance + normalized cross-correlation + localized high-$Z$/void anomaly clusters to produce a **calibrated confidence score** $p \in [0, 1]$ and pixel-accurate anomaly bounding boxes.
2. **Stage B — Air-Gapped Multimodal VLM Explanation (`airgap_inference.py` + Pydantic v2 + HF Transformers)**:
   - Typed contracts in `schemas_src/sruth/cianchosaint/processing/hmgcc_hardware_forensics.py` define `HardwareComponentNode`, `CovertImplantFinding`, `XRayInspectionVerdict`, `DatasetProvenanceAttestation`, and `TwelveWeekReadinessScorecard`.
   - Under `ClearanceScope.INTERNAL` or `ClearanceScope.RESTRICTED`, [`airgap_inference.py`](../../meaisinfhoghlaim/hmgcc_poc/airgap_inference.py) **fails closed** on any non-loopback cloud URL and routes multimodal queries strictly to local **Google Gemma 4 (`26B-A4B MoE` activating only 4B params/token, or edge `E4B` for 4–8 GB VRAM laptops — Apache-2.0 licence)** via Unsloth Studio (`http://127.0.0.1:8888/v1`), whose native $1000 \times 1000$ normalized bounding-box tokenizer grounds plain-English explanations directly onto the residual heatmap. When `:8888` is offline (e.g., headless CI or minimal air-gap box), it degrades deterministically to a template-verified topological discrepancy report with zero hallucination risk.

### 3.3 Embedded DuckLake 1.0, LanceDB v2.2 (Blob V2) & CocoIndex 1.4

- **DuckLake 1.0 + DuckDB 1.5**: Stores normalized relational tables hydrated by [`dlt_sources/hardware_forensics/`](../../dlt_sources/hardware_forensics/hmgcc_counterfeit_phone_ontology.py) and [`dlt_sources/british_isles/hmgcc/`](../../../../dlt_sources/british_isles/hmgcc/__init__.py) (`counterfeit_phone_dataset_licensing`, `hardware_implant_signature_taxonomy`, `hmgcc_counterfeit_phone_bid_milestones`, `hmgcc_cocreation_challenges`) on local NVMe with ACID snapshot time-travel and zero external database daemon required in air-gap mode.
- **LanceDB Format v2.2 (Blob V2) + CocoIndex 1.4**: Stores raw multi-energy `.HIF`/`.DCS`/`.TIFF` radiographs alongside 768-d/1024-d embeddings via [`cocoindex_flows/british_isles/hmgcc/flows.py`](../../../../cocoindex_flows/british_isles/hmgcc/flows.py), cutting multimodal binary storage bloat by `> 50%` and accelerating random-access training reads by up to `68×` over legacy Parquet so onboarding a 13th+ phone model runs in under 2 hours on a single on-premises GPU.

---

## 4. Deep Integration with All Six HMGCC / GCHQ / UKIC Open-Source Platforms

Every output of the verification pipeline speaks the UK national-security open-source ecosystem natively via [`sruth/cianchosaint/agents/cianchosaint/tools/hmgcc_integrations.py`](../../agents/cianchosaint/tools/hmgcc_integrations.py) (`build_hmgcc_oss_handover_bundle`) and [`notebooks/hmgcc_cocreation_poc_workbench.py`](../../../../notebooks/hmgcc_cocreation_poc_workbench.py):

| Upstream HMGCC / GCHQ / UKIC Repo | Licence | Cianchosaint Integration Surface | Concrete Handover Artefact & Operational Role |
| :--- | :--- | :--- | :--- |
| **[`gchq/Bailo`](https://github.com/gchq/Bailo)** | `Apache-2.0` | `hmgcc_integrations.py` + [`bonneagar/stacks/bailo/`](../../../../bonneagar/stacks/bailo/compose.yaml) | Emits **Bailo v2 Model Cards & Data Cards** (`schemaId`, `overview`, empirical precision/recall/F1/latency, `trlLevel`, and `ipProvenance` attesting 100% `deliverable_to_hmgcc=True` lineage) for compliant ML lifecycle governance. |
| **[`gchq/Gaffer`](https://github.com/gchq/Gaffer)** | `Apache-2.0` | `hmgcc_integrations.py` + [`bonneagar/stacks/gaffer/`](../../../../bonneagar/stacks/gaffer/compose.yaml) | Serializes smartphone PCB component adjacency graphs, OEM/ODM platform lineage, and anomalous implant edges as native `uk.gov.gchq.gaffer.data.element.Entity` and `Edge` JSON elements ready for Gaffer `MapStore` / `AccumuloStore` ingest. |
| **[`gchq/stroom`](https://github.com/gchq/stroom)** | `Apache-2.0` | `hmgcc_integrations.py` + [`stroom_query.py`](../../agents/cianchosaint/tools/stroom_query.py) | Streams structured `event-logging` JSONL audit records (`EventTime`, `EventSource`, `EventDetail`, `Classification="OFFICIAL"`, scan SHA-256, confidence score, and HITL customs officer disposition) into Stroom pipelines. |
| **[`gchq/CyberChef`](https://github.com/gchq/CyberChef)** | `Apache-2.0` | `hmgcc_integrations.py` + [`cyberchef_execute.py`](../../agents/cianchosaint/tools/cyberchef_execute.py) | Exports deterministic offline CyberChef recipe JSON specs for inspecting `.HIF`/`.DCS` binary headers, USB/EDID/TLV serialization descriptors, and anomalous firmware/payload entropy (`requires_hitl_confirmation=True`). |
| **[`Device-Security-Guidance-Configuration-Packs`](https://github.com/ukncsc/Device-Security-Guidance-Configuration-Packs)** | `Apache-2.0` (Crown Copyright) | `hmgcc_integrations.py` + [`ncsc_device_security_status.py`](../../agents/cianchosaint/tools/ncsc_device_security_status.py) | Evaluates the host Ubuntu LTS / Windows 11 workstation against NCSC/HMGCC device hardening baselines: no Wi-Fi/Bluetooth active requirement, wired USB/Ethernet peripherals only, full-disk encryption, zero cloud egress, and local Stroom audit logging. |
| **[`mi6/ic-ui-kit`](https://github.com/mi6/ic-ui-kit)** (`@ukic/react`) | `MIT` / `OGL v3.0` | [`notebooks/hmgcc_cocreation_poc_workbench.py`](../../../../notebooks/hmgcc_cocreation_poc_workbench.py) | Applies the UK Intelligence Community Design System (co-created by MI6, GCHQ, MI5, and HMGCC) colour palette (`--ic-classification-official: #2b71c7`), accessible WCAG AA contrast tokens, typography, and `OFFICIAL` classification banner across the customs triage UI. |

---

## 5. Two-Mode Bonneagar Infrastructure: Sovereign Enclave vs. Wired Air-Gap Box

All infrastructure stacks under [`bonneagar/stacks/`](../../../../bonneagar/stacks/bailo/compose.yaml) obey the 6-file `GOLD_STANDARD` contract (`compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, `.env.example`) validated by `preflight-blueprint.py` and `stack-doctor.sh`:

1. **Mode A — Sovereign British Isles R&D Enclave (`Komodo v2` + `Pangolin EE` + `Locket` / `Infisical`)**:
   - Used during pre-handover synthetic CAD-to-X-ray generation and automated CI benchmarking.
   - Komodo Core orchestrates declarative GitOps stack procedures bound strictly to internal subnets; **Pangolin** (WireGuard-backed identity-aware zero-trust proxy with flat `${PANGOLIN_SITE_NICE_ID:-...}` site connectors, PocketID passkey OIDC, and TinyAuth RBAC) exposes `bailo`, `gaffer`, and `hmgcc-poc` exclusively under `private-resources:`.
   - **Infisical (`v0.167.8`) + Locket sidecar** injects scoped credentials into in-memory `tmpfs` mounts (`0400`, non-root UID/GID), ensuring zero plaintext `.env` files ever touch disk.
2. **Mode B — 100% Offline Wired HMGCC Sponsor Appliance (`bonneagar/stacks/hmgcc-poc/compose.airgap.yaml`)**:
   - Engineered specifically for HMGCC / Cranfield University premises evaluation and customs freight-terminal pilots where internet and wireless connectivity are physically absent.
   - Runs over a Docker bridge network configured with **`internal: true`** (kernel-enforced zero default route / zero external egress), mounting pre-hashed read-only GGUF weights (`gemma-4-26B-A4B-it-GGUF` / `gemma-4-E4B-it-GGUF`), the royalty-free LanceDB v2.2 golden reference library, the topological verification service, the UKIC `ic-ui-kit` workbench, and local Bailo/Gaffer/Stroom sinks from signed USB/SSD handover media over wired interconnects only.
