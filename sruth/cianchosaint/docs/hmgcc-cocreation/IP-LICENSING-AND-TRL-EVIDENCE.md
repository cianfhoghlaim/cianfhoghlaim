# IP Licensing, Dataset Provenance Firewall & UKRI/STFC TRL Evidence

> **Challenge:** HMGCC Co-Creation — *Counterfeit phone finder* (`78b7c162_723371b5_1796036144.pdf`, OFFICIAL)  
> **Commercial Collaborator:** Cranfield University (contracting & funding vehicle for HMGCC + Dstl Co-Creation)  
> **Companion Governance:** [`sruth/cianchosaint/LICENSE.md`](../../LICENSE.md) · [`sruth/cianchosaint/docs/TRL-COMPLIANCE.md`](../TRL-COMPLIANCE.md) · [`openspec/changes/2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1/`](../../../../openspec/changes/archive/2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1/proposal.md)

---

## 1. HMGCC Co-Creation & Cranfield University Commercial IP Clauses

The official **Counterfeit phone finder** challenge brief (`78b7c162_723371b5_1796036144.pdf`, Pages 3, 8, and 9) establishes three binding intellectual-property and commercial exploitation conditions:

1. **Foreground IP Retained by Solution Provider (`FAQ #1`, Page 9)**:
   > *"As per the HMGCC Co-Creation terms and conditions, project IP shall belong exclusively to the solution provider, granting the Authority a non-exclusive, royalty free licence."*
2. **Mandatory Open-Format Royalty-Free Training Dataset Handover (`Project scope — Deliverables`, Page 3)**:
   > *"The software prototype and training dataset, handed over to the sponsors. Supply the dataset in an open format with a royalty-free license for internal use."*
3. **Dual-Use Commercial Exploitation Encouraged (`FAQ #2`, Page 9 & Stage 1/2 Rubric, Pages 6–7)**:
   > *"National security users include a wide range of different UK government departments which varies from challenge to challenge. This is a modest market and so we would encourage solution providers to consider dual use and commercial exploitation."*  
   Contracting and milestone funding (`£60,000 ex-VAT` across 12 weeks; not grant funding — covers 100% of time, materials, overheads, and indirect costs) are executed via **Cranfield University**.

---

## 2. ADR-004 Option C: Surgical `Apache-2.0` Deliverable Carve-Out vs. `BUSL-1.1 v2` Platform Boundary

To satisfy Cranfield University / HMGCC Co-Creation's non-exclusive royalty-free Authority licence **and** preserve friction-free dual-use commercial spin-out without weakening the British-Isles-only public-sector protections of the broader `cianchosaint` OSINT platform, we apply **ADR-004 Option C** (documented in [`TRL-COMPLIANCE.md` §9](../TRL-COMPLIANCE.md)):

| Architectural Zone | Repository Paths | Governing Licence & Grant | Rationale & Legal Isolation |
| :--- | :--- | :--- | :--- |
| **Zone 1 — Carved-Out HMGCC Contract Deliverable Software** | Standalone packaged build of `sruth/cianchosaint/meaisinfhoghlaim/hmgcc_poc/`, `.HIF`/`.DCS`/raster loaders, `hmgcc_hardware_forensics.py` schemas, `hmgcc_integrations.py` (Bailo/Gaffer/Stroom/CyberChef/Device-Security adapters), `notebooks/hmgcc_cocreation_poc_workbench.py`, and `bonneagar/stacks/hmgcc-poc/compose.airgap.yaml` | **Foreground IP owned by Licensor (`Cian Pierce Lyons / Cianfhoghlaim`)**; delivered to HMGCC / Dstl / Cranfield University under **explicit `Apache-2.0` + Perpetual Non-Exclusive Royalty-Free UK Crown Internal-Use Licence** | Zero `BUSL-1.1` non-commercial restriction on HMGCC/MoD/Home Office/Border Force operational deployment or on our post-Stage-1 dual-use commercial licensing to air-freight and electronics-authentication customers. Enforced by zero imports from `BUSL-1.1`-only policing/political modules. |
| **Zone 2 — Carved-Out Deliverable X-Ray Training & Validation Dataset** | Exported LanceDB v2.2 / Parquet / TIFF+JSON archive filtered strictly to `deliverable_to_hmgcc == True` (`gVirtualXRay` synthetic scans + `COMPASS-XP` + `FICS PCB X-ray` + permissive CAD templates) | **Open Format + Perpetual Royalty-Free Internal-Use Licence (`CC BY 4.0` / `BSD-3-Clause-generated`)** | Satisfies `78b7c162` Page 3 verbatim (*"open format with a royalty-free license for internal use"*). Verified automatically by `DatasetProvenanceAttestation` and Bailo Data Card v2 export gate. |
| **Zone 3 — Retained Core CIANCHOSAINT Monorepo** | `sruth/cianchosaint/dlt_sources/{cianchosaint,road_safety}/`, 24 per-constituency policing/oversight ADK agents, `osint_allowlist.yaml`, multi-tenant Komodo/Pangolin fleet orchestration, and sibling `sruth/*` realms | **`BUSL-1.1-v2-cianchosaint`** ([`LICENSE.md`](../../LICENSE.md) — British-Isles public-sector Additional Use Grant, 3-step foreign-use gate, warrant-to-enforce; converts to `AGPL-3.0` after 4 years) | Note that HMGCC is *already* an explicitly named British Isles beneficiary under `LICENSE.md` Clause `(b)(x)` (*"His Majesty's Government Communications Centre (HMGCC)"*), while ADR-004 Option C ensures the handed-over Counterfeit Phone Finder prototype & dataset carry zero BUSL commercial/redistribution friction. |

### Third-Party Open-Source Dependency Licence Audit (100% Royalty-Free Compatible)

| Component | Role in Prototype & 12-Week Deliverable | Upstream Licence | Deliverable Handover Compatible? |
| :--- | :--- | :--- | :---: |
| **`gVirtualXRay` (`gVXR` / `SimpleGVXR`)** | GPU Beer-Lambert 2D multi-energy & 3D CT synthetic X-ray forward projection | `BSD-3-Clause` | **Yes** |
| **`TIGRE` / `ASTRA Toolbox`** | 3D cone-beam CT slice reconstruction from `gVXR` projections | `BSD-3-Clause` / `GPL-v3` (offline build tool; runtime inference does not link GPL) | **Yes** (BSD-3 `gVXR` / pure Python-Rust runtime) |
| **Google `Gemma 4` (`26B-A4B MoE`, `E4B`)** | On-premises multimodal Vision-Language explainability & $1000\times 1000$ bbox grounding | `Apache-2.0` | **Yes** |
| **Alibaba `Qwen 3.6` (`35B-A3B MoE`)** | Optional secondary local agentic verifier (`:8889/v1`) | `Apache-2.0` | **Yes** |
| **`dicos.rs` & `roxel`** | Pure-Rust NEMA DICOS (`.DCS`) 3D security CT parser & WebGPU volume viewer | `MIT` / `Apache-2.0` | **Yes** |
| **GCHQ `Bailo`, `Gaffer`, `Stroom`, `CyberChef`** | ML compliance cards, PCB/supply-chain graph store, OFFICIAL event-logging, binary inspection | `Apache-2.0` | **Yes** |
| **NCSC `Device-Security-Guidance-Configuration-Packs`** | Air-gapped & wired workstation compliance policy baselines | `Apache-2.0` (Crown Copyright) | **Yes** |
| **UKIC `ic-ui-kit` (`@ukic/react`)** | Intelligence Community Design System components & typography | `MIT` / `OGL v3.0` | **Yes** |
| **`DuckDB 1.5`, `DuckLake 1.0`, `LanceDB v2.2`, `dlt`, `CocoIndex 1.4`, `Pydantic v2 + HF Transformers`, `Marimo`, `TanStack Start`** | Local embedded lakehouse, Blob V2 multimodal storage, typed VLM schemas, reactive analyst UI | `MIT` / `Apache-2.0` | **Yes** |
| **Bria `FIBO` (8B DiT)** | *Optional internal R&D clutter exploration only* | Non-Commercial base licence | **EXCLUDED** (`deliverable_to_hmgcc=False`; never used for handed-over dataset) |

---

## 3. Strict Dataset Provenance Firewall (`deliverable_to_hmgcc=True` vs `False`)

Nearly all famous academic airport-baggage X-ray datasets prohibit commercial or government contract redistribution (`CC BY-NC` / `Research-Only`). Our DLT ontology ([`hmgcc_counterfeit_phone_ontology.py`](../../dlt_sources/hardware_forensics/hmgcc_counterfeit_phone_ontology.py)) and PoC exporter enforce a **fail-closed boolean gate** (`deliverable_to_hmgcc`):

### 3.1 Approved Royalty-Free Deliverable Assets (`deliverable_to_hmgcc = True`)

| Asset Class / Repository | Scale & Modality | Licence | Role in Handed-Over HMGCC Dataset |
| :--- | :--- | :--- | :--- |
| **`physics_guided_synthetic_xray_mutations`** (`hmgcc_poc` / `gVirtualXRay`) | Multi-angle 2D dual-energy (`.HIF`/`.TIFF`/`.BMP`/`.JPEG`) & 3D CT (`.DCS`) golden + 4-class mutated smartphone scans | `generated_royalty_free` (`BSD-3-Clause` engine over permissive CAD) | **Primary labelled make/model & implant training corpus**; enables `< 2 hr` onboarding of new phone models without manual warehouse scanning. |
| **`COMPASS-XP`** (Griffin, Caldwell & Andrews; Zenodo `2654887`) | `11,568` images (`1,928` poses × `501` objects × `6` modalities: RGB + Low-E, High-E, Density, Colour, Greyscale X-ray) | `CC BY 4.0` | **Deliverable real dual-energy calibration set**; anchors $Z_{\text{eff}}$ pseudo-colour transfer and authentic parcel background clutter. |
| **`FICS PCB X-ray & FPIC`** (University of Florida) | 3D X-ray CT slice stacks + raw unaligned 2D PCB X-rays + optical PCB annotations | `CC BY 4.0` | **Deliverable real multi-layer PCB tomography set**; calibrates copper trace/via attenuation density and BGA/shield-can textures. |
| **`Zenodo 21700 Li-Ion EDDT`** (Zenodo `23320488`) | Energy-Dispersive X-ray Diffraction Tomography cross-sections of commercial Li-ion cells | `CC BY 4.0` / Open Access | **Deliverable real battery density baseline**; calibrates authentic wound electrode attenuation vs counterfeit pouch voids. |
| **`open_ecad_3d_component_geometries`** | Parametric 3D `.STL` meshes derived from Apple Accessory Design Guidelines (R20/R21), OEM Self-Service Repair manuals, **Fairphone 3/4/5/Gen 6 open schematics**, **post-180-day US FCC Internal Photos** (47 CFR § 0.457 / KDB 726920 D01), and audited `CC0` / `CC BY 4.0` Sketchfab & KiCad footprints | `permissive_royalty_free` (`CC0` / `CC BY 4.0` / factual dimensions) | **Deliverable golden reference CAD/topology library** powering visual component overlays and new-model retraining. |
| **Sprint 2 Physical Test Specimen Scans** | Real X-ray / CT scans captured during Sprint 2 on project-procured genuine & clone handsets | **100% Project Foreground IP** | **Deliverable independent real-hardware validation & holdout set** handed over royalty-free to HMGCC. |

### 3.2 Quarantined Benchmark-Only Assets (`deliverable_to_hmgcc = False` — Hard-Blocked from Handover)

| Quarantined Corpus | Scale | Restrictive Licence | Permitted Internal R&D Use Only (Never Exported to HMGCC) |
| :--- | :--- | :--- | :--- |
| **`HiXray`** (`askarikzm`) | `45,364` dual-energy JPGs (`Mobile_Phone`, `Portable_Charger`) | `CC BY-NC 4.0` / Research-Only | External academic zero-shot occlusion benchmark comparison in literature review only; **0 bytes** in model weights or handed-over dataset. |
| **`LDXray` & `DualXrayBench`** (CVPR 2026) | `146,997` paired orthogonal top/side X-ray scans | Academic Research-Only | Dual-view geometric angle evaluation protocol reference only; **hard-blocked** from handover. |
| **`PIDray`, `PIXray`, `CLCXray`** | `124,486` + `5,046` cluttered baggage scans | Research-Only / No Commercial Use | Easy/Hard/Hidden occlusion tier benchmark metric design only; **hard-blocked** from handover. |
| **`SIXray` & `GDXray`** | `1,059,231` + `19,407` scans | Research / Education Only | Extreme class-imbalance false-positive calibration reference only; **hard-blocked** from handover. |
| **`ALERT CT (TO4)`** (Northeastern Univ.) | `188` 3D CT baggage volumes (`1.291 mm³` voxels) | DHS Academic Research Dataset | Voxel pitch & MHU attenuation curve reference only; **hard-blocked** from handover. |
| **`Glimpse 1,000+ Battery CT`** (Figshare `25330501`) | `1,015` 3D industrial CT battery stacks | `CC BY-NC-SA 4.0` | Statistical batch-variance literature reference only; **hard-blocked** from handover (avoids ShareAlike/NC infection). |
| **`iFixit` Raw Photos & `Lumafield` Voyager Scans** | Web teardowns & 3D CT showcases (e.g., O.MG Cable, fake iPhone 15 Pro Max) | `CC BY-NC-SA` / Proprietary Showcase | Human engineering inspection to verify factual macro-anomaly phenomenology; **0 raw images/meshes copied**. |

---

## 4. UKRI / STFC Technology Readiness Level (TRL) Evidence Matrix

Per `78b7c162` FAQ #11 (*"Can you explain the Technology Readiness Level (TRL)? Please see the UKRI definition for further detail"*) and [`sruth/cianchosaint/docs/TRL-COMPLIANCE.md`](../TRL-COMPLIANCE.md), every assessment uses the verbatim 9-level UKRI / STFC scale and enforces CIANCHOSAINT's conservative TRL invariants (`target_trl - current_trl >= 2`, `osint_ceiling_enforced = true`, `analyst_review_required = true`):

- **OpenSpec Change ID**: `2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1`
- **Day-0 Baseline (`current_trl`)**: **`TRL 4`** — *technology basic validation in a laboratory environment*
- **HMGCC 12-Week Contract Minimum**: **`TRL 5`** — *technology basic validation in a relevant environment*
- **Committed 12-Week Contract Handover**: **`TRL 6`** — *technology model or prototype demonstration in a relevant environment* (directly answering Stage 2 Feasibility: *"Will the proposal exceed the minimum TRL?"*)
- **Post-Contract Follow-On Target (`target_trl`)**: **`TRL 7`** — *technology prototype demonstration in an operational environment* (`target_trl - current_trl = 3 >= 2`)

| UKRI / STFC TRL Level & Verbatim Definition | Milestone Gate | Concrete, Auditable Engineering Evidence |
| :--- | :--- | :--- |
| **TRL 1–3**: *Basic principles observed → concept formulated → analytical & experimental critical function PoC* | Completed (Pre-Bid) | Polychromatic Beer-Lambert attenuation equations, 0.5–2.0 mm freight-scanner resolution bounds, FCC 180-day KDB 726920 CAD pipeline, and typed Pydantic v2 + HF Transformers schema `hmgcc_hardware_forensics.py`. |
| **TRL 4 (Current Day-0 Baseline)**: *technology basic validation in a laboratory environment* | **Achieved Today (Dec 2026 / Jan 14 Stage 1 Bid)** | Working offline Condensed PoC ([`meaisinfhoghlaim/hmgcc_poc/`](../../meaisinfhoghlaim/hmgcc_poc/__init__.py): 12 models / 5 OEMs, 60-scan `F1=1.0000`, `FP=0`, `IoU=0.8740`, `31.13 ms/scan`), 5 HMGCC OSS adapters ([`hmgcc_integrations.py`](../../agents/cianchosaint/tools/hmgcc_integrations.py)), 6-file `GOLD_STANDARD` + `compose.airgap.yaml` stacks ([`bonneagar/stacks/hmgcc-poc/`](../../../../bonneagar/stacks/hmgcc-poc/compose.yaml)), UKIC `ic-ui-kit` Marimo workbench ([`notebooks/hmgcc_cocreation_poc_workbench.py`](../../../../notebooks/hmgcc_cocreation_poc_workbench.py)), passing `pytest` suites, and `openspec validate --strict` exit 0. |
| **TRL 5 (HMGCC Mandatory 12-Week Floor)**: *technology basic validation in a relevant environment* | **Week 8 Gate (End of Sprint 2)** | Full 3D `.STL` → `gVirtualXRay` + real `COMPASS-XP`/`FICS` + physical genuine/clone handset X-ray validation across **14 phone models / 5 OEMs**; native `.HIF`, `.DCS` (`dicos.rs`), `.TIFF`, `.BMP`, `.JPEG` ingestion; **`> 85%` independent validation accuracy** (exceeding `> 80%` desirable target) running offline on target Ubuntu/Windows 11 COTS GPU hardware. |
| **TRL 6 (Committed Week 12 Contract Deliverable)**: *technology model or prototype demonstration in a relevant environment* | **Week 12 Handover (End of Sprint 3)** | Self-contained zero-cloud air-gapped on-premises customs triage demonstrator ("Evelyn Rogers" & "TJ" workflow in UKIC `ic-ui-kit` + `roxel` WebGPU 3D inspector), `< 2 hr` automated 15th-model onboarding script, signed royalty-free LanceDB v2.2 open dataset archive, Bailo v2 Model/Data Cards, Gaffer topology pack, Stroom `OFFICIAL` audit feed, and Final Technical Report handed over to HMGCC / Cranfield University. |
| **TRL 7 (`target_trl` — Phase 2 Operational Pilot)**: *technology prototype demonstration in an operational environment* | **Post-Week-12 Follow-On (`FAQ #6` Stage 2 Funding / Dual-Use Pilot)** | Live inline shadow-mode integration alongside a Smiths HI-SCAN / DICOS CT conveyor tunnel at a UK Border Force / HMRC international mail or express air-freight sorting hub. |

---

## 5. Protective Security, Supply-Chain & Trusted Research Compliance

Per `78b7c162` Pages 5 & 10 (*Eligibility*, *FAQs #8–#12*, and *Further considerations*) and HMGCC Co-Creation house standards:
- **Classification & Personnel Vetting**: All 12-week contract work executes at **OFFICIAL**; project personnel are ready to complete **BPSS (Baseline Personnel Security Standard)** verification prior to the **19 March 2027** kick-off.
- **UK Sanctions, Arms Embargoes & NS&I Act 2021**: Zero collaboration, equity, sub-contracting, or cloud routing involving countries subject to UK Government trade sanctions or arms embargoes; full alignment with the **National Security and Investment Act 2021** and **NPSA / NCSC Trusted Research and Secure Innovation** Core Security Measures (air-gapped build reproducibility, cryptographic SHA-256 SBOMs, Locket `tmpfs` secret isolation, and Supplier foreground IP protection).
- **Cyber Essentials / Cyber Essentials Plus**: Endpoint, firewall, patch-management, MFA, and least-privilege workstation controls conform to **Cyber Essentials** (ready at contract award) and **Cyber Essentials Plus** + NCSC `Device-Security-Guidance-Configuration-Packs` (audited by `hmgcc_integrations.py` prior to kick-off).
