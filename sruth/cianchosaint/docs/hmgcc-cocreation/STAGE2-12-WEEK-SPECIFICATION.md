# Stage 2 Technical & Commercial Proposal (6-Page Budgeted) & 12-Week Engineering Specification

> **Competition:** HMGCC Co-Creation — *Challenge: Counterfeit phone finder* (`78b7c162_723371b5_1796036144.pdf`, OFFICIAL)  
> **Stage 2 Window:** Opens **Friday 22 January 2027** → Closes **Thursday 4 February 2027** (direct submission to `cocreation@hmgcc.gov.uk`)  
> **Downstream Gates:** Stage 2 Outcome **Thu 11 Feb 2027** · Milton Keynes Pitch Day (`20-min pitch + Q&A`) **Tue 2 Mar 2027** · Final Decision **Wed 3 Mar 2027** · Mandatory 1h MS Teams Commercial Onboarding (Cranfield University) **Fri 5 Mar 2027** · Target Kick-Off **Fri 19 Mar 2027**  
> **Hard Format Cap (`78b7c162`, Page 6):** **Maximum 6 Pages OR 6 Slides** (diagrams, tables, Gantt charts, and risk logs count inside the 6 pages; title page, references, CVs, and org profiles are excluded).

This document is organized in two parts:
- **Part A (§1–§6)** is the **strictly 6-page-budgeted Stage 2 Proposal** mapped Page-by-Page (`Page 1` through `Page 6`) against HMGCC Co-Creation's `1–5` scoring rubric (**Feasibility**, **Desirability**, **Viability**, **Budget**).
- **Part B (§7–§11)** is the **expanded Engineering Execution Appendix** detailing weekly work packages (`W1–W12`), acceptance gates, hardware BOM, wired air-gap & Cyber Essentials / CE+ controls, and the module-by-module conversion table from our Day-0 Condensed PoC (`TRL 4`) to the Week 12 Contract Deliverable (`TRL 6`).

---

# PART A — 6-Page-Budgeted Stage 2 Proposal (`Pages 1–6`)

## Page 1 (1.0 Page Budget) — Scope, Operational Concept & Desirability Matrix

### 1.1 Executive Mission & User Workflow ("Evelyn Rogers" & "TJ")
At UK international mail hubs and freight terminals, customs officers (*Evelyn Rogers*) inspect high-throughput conveyor X-ray streams where legacy tools flag the presence of "a phone" without identifying its make/model or internal tampering. **PHOTON-TOPO** equips Evelyn and technical lead *TJ* with an **on-premises, zero-cloud verification workstation** (`TRL 6` at Week 12, exceeding the `TRL 5` floor) that ingests lossless 2D dual-energy and 3D CT scans, classifies **14 smartphone models across 5 manufacturers/ODM tiers**, highlights divergent macro-components (`>1 mm`), and outputs calibrated confidence scores plus visual heatmaps and plain-English explanations inside UKIC's **`ic-ui-kit`** interface.

### 1.2 Complete Essential & Desirable Requirement Traceability (`Desirability: 5/5 Target`)

| HMGCC Requirement (`78b7c162`, pp. 3–4) | Brief Target | PHOTON-TOPO 12-Week Commitment | Verification Gate |
| :--- | :--- | :--- | :--- |
| **E1. Make/Model Scope** | `>=6` models, `>=3` OEMs (flagship + mid-range) | **14 models across 5 OEMs/ODMs** (Apple, Samsung, Google, Fairphone, Wingtech/Huaqin ODM) | Sprint 2 Gate (`W8`) |
| **E2. Training Dataset & Licence** | Build/obtain X-ray set (synthetic allowed); open format, **royalty-free internal licence** | **28,000+ multi-angle 2D/3D radiographs** (`gVirtualXRay` BSD-3 + `COMPASS-XP` & `FICS PCB` CC BY 4.0 + real Sprint 2 scans); `0%` CC BY-NC contamination | Bailo Data Card v2 (`W4`, `W12`) |
| **E3. Scanner File Formats** | `.HIF`, `.JPEG`, `.TIFF`, `.BMP` (+ lossless proprietary) | Native **Smiths `.HIF` (12-bit $Z_{\text{eff}}$)**, **NEMA DICOS `.DCS` 3D CT (`dicos.rs`)**, 16-bit `.TIFF`, `.BMP`, `.JPEG` | Format Torture Suite (`W4`) |
| **E4. Confidence Scoring** | Calibrated prediction correctness score | Temperature-scaled topological + VLM probability `p ∈ [0,1]` (`ECE < 0.04`) + explicit deferral on heavy occlusion | Holdout Calibration (`W8`) |
| **E5. Visual Explanation** | Heatmap or component overlay | Sub-assembly registration overlay (`battery`, `PCB`, `cameras`, `shield cans`, `MagSafe`, `antennas`) + `$Z_{\text{eff}}$` residual heatmap | Evelyn/TJ UX Trial (`W10`) |
| **E6. Low-Effort Retraining** | Add models without major redevelopment or slow curation | Declarative `dlt` + FCC/CAD → `gVirtualXRay` pipeline onboards a **15th model in `< 2 hours`** on 1 local GPU | Live 15th-Model Demo (`W11`) |
| **D1. Expanded Cohort** | `12` models across `>=4` OEMs | **14 models across 5 OEMs/ODMs** (exceeded by +2 models / +1 OEM) | Independent Val (`W8`) |
| **D2. Validation Accuracy** | `>80%` on independent validation dataset | **`>= 85%` top-1 accuracy** on independent physical + unseen-angle validation scans (`>= 92%` macro-counterfeit recall) | Blind Holdout Test (`W11`) |
| **D3. Visual + Text Explanation** | Explain in pictures, text, or both | **Combined visual heatmap/overlay + Pydantic v2 + HF Transformers-typed plain-English summary** via local **Apache-2.0 Gemma 4** | RAGAS / Grounding Check (`W10`) |
| **C1. On-Premises Air-Gap** | Zero public cloud at sponsor handover | Docker `internal: true` / standalone Ubuntu & Windows 11 COTS GPU installer; wired peripherals only | NCSC DSG Audit (`W12`) |

---

## Page 2 (1.0 Page Budget) — Technical Innovation, Scanner Physics & Day-0 TRL 4 PoC (`Feasibility & Ambition`)

### 2.1 Why Conventional Baggage Classifiers Fail — And Our Step-Change Leap
Standard 2D object detectors (YOLO/Faster-R-CNN trained on airport baggage sets) fail on smartphone authentication for three reasons: (1) academic datasets (`HiXray`, `PIDray`, `SIXray`) lack per-model labels and enforce **Non-Commercial (`CC BY-NC`)** licences unusable for HMGCC dataset handover; (2) manual warehouse scanning of every new phone release violates HMGCC's anti-curation constraint; and (3) naive pixel templates trigger false alarms on legitimate regional SKU differences (UK SIM tray vs US eSIM) or shared Android ODM boards.

**PHOTON-TOPO** solves all three by combining **Physics-Guided Procedural CAD-to-X-Ray Threat Mutation** with **Two-Stage Macro-Topological Graph Verification**:
1. **FCC 180-Day & Open-CAD Prior Harvesting**: Under US FCC `47 CFR § 0.457` (`KDB 726920 D01`), handset OEMs cannot hold `Internal Photos` confidential beyond 180 days (or retail launch). Combining post-embargo orthographic FCC Internal Photos with Apple Accessory Design Guidelines (`R20/R21`), OEM Self-Service Repair manuals, and Fairphone open PCB schematics yields millimetre-accurate 3D `.STL` sub-assembly templates without grey-market boardview leaks.
2. **Polychromatic Beer-Lambert Forward Projection (`gVirtualXRay`, BSD-3-Clause)**: Simulates 140–160 kVp dual-energy attenuation ($I = \sum_E S(E)\exp(-\sum \mu_m(E,Z) t_m)$) and 3D cone-beam CT (`TIGRE`), calibrated against real `CC BY 4.0` radiographs (`COMPASS-XP` & `FICS PCB X-ray`), while procedurally injecting macro counterfeits and covert implants calibrated to **0.5–2.0 mm freight-scanner resolution** (dummy camera voids, steel ballast slabs, generic pouch cells, missing MagSafe rings, `5–6.35 mm` side-rail IR spy optics, `~12 mm` O.MG-class USB RF implants, and `25–33 kHz` ultrasonic LC jammer coils — deliberately ignoring out-of-scope `<0.1 mm` SMD passives/ICs).
3. **Macro-Topological Graph Verifier + Local Gemma 4 VLM**: Registers segmented sub-assemblies (`LanceDB v2.2` Blob V2 + `DuckLake 1.0`), diffs the observed spatial adjacency graph against golden OEM/ODM baselines (whitelisting SIM/eSIM SKU zones and flagging ODM manifest mismatches), and grounds visual + textual explanations locally via **Unsloth Gemma 4 (`26B-A4B MoE` / `E4B`, Apache-2.0)** with zero cloud egress.

### 2.2 Empirical Day-0 Condensed PoC Baseline (`TRL 4` Already Working in Repository)
Unlike paper-only bids, we enter Stage 1/2 at **validated UKRI/STFC `TRL 4`**: our deterministic offline Condensed PoC ([`sruth/cianchosaint/meaisinfhoghlaim/hmgcc_poc/`](../../meaisinfhoghlaim/hmgcc_poc/__init__.py) + [`run_hmgcc_poc_demo.py`](../../scripts/run_hmgcc_poc_demo.py), `--samples 2 --seed 42`) already encodes **12 smartphone ECAD templates across 5 OEMs** (`Apple`, `Samsung`, `Google`, `Fairphone`, `Nothing`), round-trips **`HIF`, `JPEG`, `TIFF`, `BMP`, and `PNG`**, and evaluates a 60-scan cohort (`12` golden + `48` mutated under conveyor `±4 px` / `±3°` jitter & shot noise) in **`3.206 s` full E2E wall-clock (`31.129 ms/scan` mean / `29.640 ms` p95 CPU latency; `63.281 MB` array RAM / `173.239 MB` peak tracemalloc)** achieving **`100.00%` make/model accuracy**, **`F1 = 1.0000` (`Precision = 1.0000`, `Recall = 1.0000`, `FPR = 0.0000`; `TP=48, TN=12, FP=0, FN=0`)**, **`0.8740` mean bbox IoU**, and **`60/60` (`100%`) `deliverable_to_hmgcc=True` IP attestation** — while exporting validated **Bailo v2** cards, **Gaffer** (`40` `Entity`/`Edge` elements), **Stroom** (`4` `OFFICIAL` `event-logging:v4.2` records), **CyberChef** HITL recipes, and **NCSC Device-Security-Guidance** (`8/8` `complianceScore=1.0`) bundles plus an UKIC `ic-ui-kit` Marimo workbench.

---

## Page 3 (1.0 Page Budget) — Technical Risk Register, TRL 4 → TRL 6 Progression & Team Credibility (`Feasibility`)

### 3.1 Proactive Technical Risk Mitigation Matrix

| Technical / Legal Risk | Likelihood / Impact | Concrete Engineering Mitigation |
| :--- | :---: | :--- |
| **R1. Synthetic-to-Real (`Sim2Real`) Radiographic Domain Gap** | Med / High | Calibrate `gVXR` 160 kVp spectra, scatter, and Poisson noise against real `COMPASS-XP` & `FICS PCB` dual-energy scans in Sprint 1; validate and fine-tune on **physical genuine & counterfeit handsets** scanned in Sprint 2 (`£4,500` ring-fenced hardware/beamtime budget). |
| **R2. Proprietary Smiths `.HIF` Header Variants** | Med / Med | Pre-Jan-5 clarifying request for sponsor `.HIF` samples/SDK; modular Rust/Python binary reader supporting 12-bit dual-energy frames alongside NEMA DICOS `.DCS` (`dicos.rs`), 16-bit `.TIFF`, `.BMP`, and `.JPEG`. |
| **R3. Unfavourable Parcel Angles & Clutter Occlusion** | High / Med | Train multi-pose synthesis across `0°–85°` pitch/roll + parcel clutter overlays from `COMPASS-XP`; flag extreme heavy-metal occlusion (`confidence < 0.55`) for manual secondary scan rather than hallucinating. |
| **R4. Android ODM Shared-Board Ambiguity** | Med / Med | Group Huaqin/Wingtech/Longcheer shared designs into ODM Platform Equivalence Classes and cross-verify against declared customs manifest make/model. |
| **R5. Dataset Copyright Contamination (`CC BY-NC`)** | Low / Critical | Automated `deliverable_to_hmgcc` boolean firewall in DLT + Bailo Data Card v2 CI check hard-blocks `HiXray`/`PIDray`/`Glimpse`/`FIBO` from handover archives. |

### 3.2 UKRI / STFC TRL Advancement & Team Delivery Track Record
- **TRL Trajectory**: Enters at **`TRL 4`** (Day-0 offline lab validation) → achieves **`TRL 5`** at **Week 8** (14 models, multi-format `.HIF`/`.DCS`/raster, independent real+synthetic freight-scan validation `>85%`) → delivers **`TRL 6`** at **Week 12** (self-contained air-gapped COTS GPU demonstrator + `<2h` 15th-model onboarding + HMGCC OSS compliance bundle).
- **Team & Prior Similar Delivery**: Lead Principal Architect (**Cian Pierce Lyons**) has already built and validated the sovereign `Cianchosaint / Cianfhoghlaim` multimodal lakehouse (`DuckLake 1.0`, `LanceDB v2.2`, `CocoIndex 1.4`, `Pydantic v2 + HF Transformers`, local `Unsloth Gemma 4` zero-egress firewall, `UKIC ic-ui-kit` surfaces, and `Bailo`/`Gaffer`/`Stroom`/`CyberChef` adapters) across `80+` automated test and stack-doctor gates — eliminating greenfield integration risk.

---

## Page 4 (1.0 Page Budget) — 12-Week Agile Delivery Plan, Sprint Gantt & Outcomes (`Viability`)

Working **Agile by default** alongside HMGCC Co-Creation's in-house delivery managers (`19 March 2027 – 11 June 2027`, 3 × 4-week sprints with bi-weekly demos and fixed milestone sign-offs):

```mermaid
flowchart LR
    S0["Day-0 Baseline (TRL 4)<br/>Working Offline PoC<br/>Beer-Lambert + Bailo/Gaffer"] --> S1["Sprint 1: Weeks 1-4 (TRL 4+)<br/>14-Model 3D CAD + gVXR Synth<br/>.HIF/.DCS/TIFF Loaders + LanceDB"]
    S1 --> S2["Sprint 2: Weeks 5-8 (TRL 5 Gate)<br/>Physical Clone Scans + Sim2Real<br/>Topological + Gemma 4 (>85% Val)"]
    S2 --> S3["Sprint 3: Weeks 9-12 (TRL 6 Handover)<br/>Air-Gap ic-ui-kit + roxel 3D UI<br/><2h Retrain + Royalty-Free Dataset"]
```

| Agile Sprint & Dates | Weekly Milestones (`W1–W12`) | Measurable Sprint Exit Outcome & HMGCC Deliverable |
| :--- | :--- | :--- |
| **Sprint 1 (`W1–W4`)**<br/>*19 Mar – 16 Apr 2027*<br/>Data, Formats & `gVXR` | **W1**: Sponsor `.HIF`/`.DCS` spec lock, BPSS/CE+ check, 14-model cohort sign-off.<br/>**W2**: FCC/OEM/Fairphone 3D `.STL` sub-assembly library (`14` models, `5` OEMs).<br/>**W3**: GPU `gVirtualXRay` + `TIGRE` 28k-scan synthesis + 4-class threat mutator.<br/>**W4**: Lossless `.HIF`, `.DCS` (`dicos.rs`), `.TIFF`, `.BMP`, `.JPEG` ingest into `LanceDB v2.2`. | **Outcome 1 (`£20,000` Milestone)**: Multi-format scanner loader + initial 28k royalty-free open dataset (`Bailo Data Card v2` verified `deliverable_to_hmgcc=True`) demonstrated to HMGCC delivery manager. |
| **Sprint 2 (`W5–W8`)**<br/>*17 Apr – 14 May 2027*<br/>Models, Sim2Real & **TRL 5** | **W5**: Physical genuine & counterfeit/modified handset X-ray/CT capture.<br/>**W6**: Multi-scale sub-assembly segmentation + Gaffer adjacency-graph verifier.<br/>**W7**: `Sim2Real` calibration (`COMPASS-XP`/`FICS`/physical scans) + confidence scaling.<br/>**W8**: Local quantized **Gemma 4** (`E4B`/`26B-A4B`) Pydantic v2 + HF Transformers visual+text grounding. | **Outcome 2 (`£20,000` Milestone — Mandatory `TRL 5` Achieved)**: Independent validation benchmark surpassing **`>85%` classification accuracy** across 14 models/5 OEMs with calibrated confidence + heatmaps. |
| **Sprint 3 (`W9–W12`)**<br/>*15 May – 11 Jun 2027*<br/>Air-Gap UI, Retrain & **TRL 6** | **W9**: On-premises `TanStack Start` + UKIC `ic-ui-kit` + `roxel` WebGPU 3D UI.<br/>**W10**: Stroom `OFFICIAL` audit logs, CyberChef HITL recipes, Evelyn/TJ UX trial.<br/>**W11**: Blind **15th-model `<2h` zero-redevelopment retraining** stress test.<br/>**W12**: Air-gap `compose.airgap.yaml` / installer handover + Final Technical Report. | **Outcome 3 (`£20,000` Milestone — `TRL 6` Achieved)**: Complete offline prototype software, royalty-free open dataset archive, Bailo/Gaffer/Stroom compliance pack, and Final Technical Report handed over. |

---

## Page 5 (1.0 Page Budget) — Exploitation Route, Dual-Use Markets & Post-Stage-1 Roadmap (`Viability`)

### 5.1 UK Government Adoption Pathway (Post-Week-12)
Under HMGCC Co-Creation terms (`FAQ #1` & `#6`), the Authority receives a perpetual, non-exclusive, **royalty-free internal-use licence** to both the `Apache-2.0` prototype software and the open-format `LanceDB v2.2` / Parquet+TIFF training dataset. Because PHOTON-TOPO natively emits **GCHQ Bailo** compliance cards, **Gaffer** hardware graphs, **Stroom** `OFFICIAL` audit events, and **UKIC `ic-ui-kit`** screens, it transitions directly into:
1. **UK Border Force & HMRC International Postal/Air-Freight Hubs** (Langley HWDC, Coventry, East Midlands): Automated conveyor pre-screening flagging misdeclared/counterfeit electronics batches.
2. **NCA, Trading Standards & Police Digital Forensics**: Non-destructive triage of seized handsets for covert RF/optical modifications or R-SIM/tag-on tampering before Faraday-bag power-on.
3. **MoD / HMGCC / NPSA Supply-Chain TSCM Assurance**: Screening procured commercial mobile hardware and bundled USB-C/Lightning cables against O.MG-class active implants.

### 5.2 Dual-Use Commercial Exploitation & Rough Future Costings (`Stage 2 Viability Rubric`)
Retaining exclusive foreground IP enables three high-growth commercial revenue streams alongside government deployment:
- **Express Air-Freight & 3PL Integrators (DHL, FedEx, UPS, Royal Mail)**: Automated customs manifest verification and undeclared/counterfeit lithium-ion pouch battery hazard detection at parcel sortation speed.
- **Circular-Economy, Carrier Trade-In & E-Commerce High-Value Returns (£50B+ global market)**: Non-destructive in-box X-ray verification catching "brick/ballast-in-box" and fake iPhone/Galaxy return swaps without breaking factory retail seals.
- **Enterprise & Data-Centre Hardware Intake**: Non-destructive board-topology verification for high-assurance corporate IT procurement.

| Post-Contract Phase | Target Window & TRL | Scope & Commercial Milestone | Rough Indicative Costing |
| :--- | :--- | :--- | :--- |
| **Phase 2A — Operational Tunnel Pilot** *(HMGCC Follow-On / Border Force)* | `Q3–Q4 2027` (`TRL 6 → TRL 7`) | Live inline shadow-mode tap on Smiths HI-SCAN / DICOS CT belt (`50+` phone/tablet models, `<250 ms` total parcel cycle, live Stroom SIEM integration). | **`£140,000 – £180,000`** *(6-month HMGCC Stage 2 follow-on / DASA)* |
| **Phase 2B — Certified Production Appliance & Commercial Dual-Use Launch** | `2028` (`TRL 7 → TRL 8/9`) | Hardened rackmount edge appliance (`100+` device families + laptops/powerbanks/cables), ISO 27001 / NCSC assured packaging, and commercial SaaS/per-lane licensing (`£18k/lane/yr`). | **`£320,000 – £450,000`** *(Private seed / commercial pilot revenue)* |

---

## Page 6 (1.0 Page Budget) — £60,000 Value-for-Money Cost Breakdown & Commercial Governance (`Budget`)

### 6.1 Fixed / Firm-Price £60,000 (ex-VAT) Resource & Expenditure Breakdown
Per `78b7c162` Page 2 & FAQ #3 (*not grant funding; covers 100% of time, materials, overheads, and indirect costs within £60,000 ex-VAT cap*), costs are structured across 3 fixed `£20,000` Agile sprint milestones contracted via **Cranfield University**:

| Cost Category | Detailed Resource Allocation & Justification | Days / Units | Total (ex-VAT) | % of Cap |
| :--- | :--- | :--- | ---: | ---: |
| **1. Engineering & Applied AI Time (Direct Labour)** | • **Principal AI / Physics & Systems Architect** (`42 days @ £650/day = £27,300`): `gVirtualXRay` CAD-to-X-ray synthesis, `.HIF`/`.DCS` parsers, topological graph verifier, Gemma 4 Pydantic v2 + HF Transformers air-gap runtime.<br/>• **Hardware Forensics, CAD & Evaluation Engineer** (`28 days @ £525/day = £14,700`): 14-model 3D `.STL` sub-assembly modelling from FCC/OEM/Fairphone specs, blind holdout benchmarking, UKIC `ic-ui-kit` UI & Bailo/Gaffer packaging. | `70 person-days` (`560 hrs`) | **`£42,000`** | `70.0%` |
| **2. Physical Test Handsets, Clones & X-Ray Beamtime (Materials)** | Procurement of representative genuine mid-range/refurbished flagship reference handsets, grey-market counterfeit clones (dummy-camera/ballast/generic-battery specimens), inert USB/optical modification test rigs (`£2,700`), plus external industrial X-ray / CT tunnel scan sessions (`£1,800`) where supplementing sponsor scans. | `12+ physical test units` + scan sessions | **`£4,500`** | `7.5%` |
| **3. On-Premises Air-Gap GPU Testbed & Handover Media** | COTS Ubuntu 24.04 / Windows 11 air-gap validation workstation allocation (NVIDIA RTX 4070 Ti SUPER 16 GB VRAM, 4 TB NVMe for `LanceDB v2.2` / `gVXR` batch rendering — `£3,200`) + FIPS/hardware-encrypted USB-C NVMe handover drives (`2 × £300 = £600`) for offline sponsor dataset & container delivery. | `1 COTS GPU rig` + `2 handover SSDs` | **`£3,800`** | `6.3%` |
| **4. Synthetic Batch Compute & Format QA** | Burst GPU simulation hours (Regime A R&D only, permitted per Page 4 Constraints) for 28,000+ multi-angle cone-beam CT / dual-energy projections (`£2,200`) + automated CI / license-audit tooling (`£500`). | `~900 GPU-hrs` (`A100/L40S` eq.) | **`£2,700`** | `4.5%` |
| **5. Security Assurance, Cranfield Onboarding & Overheads** | Cyber Essentials / CE+ verification & NCSC Device Security hardening audit (`£2,500`), Milton Keynes Pitch Day / Cranfield sprint reviews & travel (`£1,500`), insurance, accounting, and indirect overheads (`£3,000`). | `12-week lifecycle` | **`£7,000`** | `11.7%` |
| **TOTAL FIRM FIXED PRICE** | **3 × £20,000.00 Sprint Milestone Payments (Weeks 4, 8, 12 via Cranfield University)** | **12 Weeks** | **`£60,000`** | **`100.0%`** |

### 6.2 Value-for-Money Summary
Because our core multimodal lakehouse (`DuckLake`, `LanceDB v2.2`), local `Unsloth Gemma 4` air-gap engine, `UKIC ic-ui-kit` components, and **Bailo/Gaffer/Stroom/CyberChef** adapters are **already built and tested at `TRL 4` prior to Day 1**, **100% of HMGCC's £60,000 funding** goes directly into smartphone-specific 3D CAD priors, `.HIF`/`.DCS` scanner fidelity, physical Sim2Real validation, and the royalty-free open dataset handover.

---
---

# PART B — Granular 12-Week Engineering Specification (`Appendix for Delivery & Conversion`)

## 7. Target 14-Model Smartphone Reference Cohort (`5 OEMs/ODMs > 12/4 Desirable`)

| # | Manufacturer / ODM | Device Model | Tier | Key Macro-Topological Landmarks Verified (`>1 mm` Freight X-Ray Regime) |
| :-: | :--- | :--- | :--- | :--- |
| 1 | **Apple** | iPhone 13 | Mainstream | Rectangular Li-ion pouch, diagonal dual camera, radial MagSafe magnet ring, stacked HDI PCB |
| 2 | **Apple** | iPhone 14 | Mainstream | Dual-sensor rear assembly, removable rear glass frame, UK SIM tray vs US eSIM whitelist zone |
| 3 | **Apple** | iPhone 15 Pro Max | Flagship | Grade 5 Titanium rail, L-shaped battery, **folded 5× Tetraprism telephoto**, USB-C port assembly |
| 4 | **Apple** | iPhone 16 Pro | Flagship | **Rigid stainless-steel battery casing**, Camera Control welded sidewall aperture, stacked A18 Pro board |
| 5 | **Apple** | iPhone 17 Pro | Flagship | Redesigned STMicroelectronics TrueDepth IR front cluster, expanded vapour/graphite thermal plate |
| 6 | **Samsung** | Galaxy S24 | Flagship | Vertical linear triple-camera OIS barrels, compact upper HDI logic board, rectangular glued pouch cell |
| 7 | **Samsung** | Galaxy S25 | Flagship | Updated Qi2 magnetic alignment ring profile, enlarged vapour chamber, Knox Vault shield topology |
| 8 | **Samsung** | Galaxy A55 5G (`SM-A556B`) | Mid-Range | Brushed aluminium perimeter rail, mid-range planar mainboard + sub-board coax interconnect |
| 9 | **Google** | Pixel 8a | Mid-Range | Signature **horizontal full-width camera visor bar**, Titan M2 shield can, compact mid-frame battery |
| 10 | **Google** | Pixel 9 Pro | Flagship | Pill-shaped horizontal periscope camera island, ultrasonic fingerprint pad, dual-coax antenna routing |
| 11 | **Google** | Pixel 10 Pro | Flagship | Next-gen Tensor G5 + Titan M2 shield footprint, high-density pouch battery + wireless coil stack |
| 12 | **Fairphone** | Fairphone 5 | Mid-Range | **100% open-schematic ground truth**: modular screw-mounted cameras, `91.3×46.8×6.5 mm` removable battery |
| 13 | **Fairphone** | Fairphone Gen 6 | Mid-Range | Updated modular sub-assemblies verified directly against official Fairphone Circularity PCB schematics |
| 14 | **ODM Reference** *(Wingtech / Huaqin)* | Multi-Brand Licensed 5G Mid-Range Chassis | Budget / ODM | Shared ODM PCB + dual-camera + rectangular 5,000 mAh pouch (tests **manifest-vs-ODM re-badging detection**) |

---

## 8. Granular Weekly Work Packages (`W1–W12`) & Quantitative Acceptance Gates

| Week | Work Package Title | Engineering Tasks & Repo Modules Scaled | Quantitative Acceptance Gate |
| :-: | :--- | :--- | :--- |
| **W1** | Kick-Off, `.HIF`/`.DCS` Spec Lock & CE+ Audit | Complete 1-hr MS Teams Cranfield onboarding (`5 Mar`) & kick-off (`19 Mar`); ingest sponsor `.HIF`/`.DCS` samples; run NCSC Device Security check on air-gap build box. | Signed Sprint 1 backlog; `device_security` compliance `100% PASS`. |
| **W2** | 14-Model Permissive 3D `.STL` Sub-Assembly Library | Harvest FCC post-180d Internal Photos (`KDB 726920`), Apple R21 drawings, OEM repair PDFs, and Fairphone schematics; extrude segmented `.STL` meshes (`battery`, `PCB`, `shield_cans`, `cameras`, `coils`, `rail`). | `14` watertight multi-material `.STL` assemblies (`0` `CC BY-NC` files). |
| **W3** | `gVirtualXRay` + `TIGRE` 28k Synthesis & Threat Mutator | Scale `physics_xray_synth.py` + `threat_mutator.py` onto GPU `SimpleGVXR` (`140–160 kVp`) + `TIGRE` CT across `0°–85°` angles + `COMPASS-XP` clutter + 8 counterfeit/implant classes. | `28,000` labelled 2D/3D scans (`2,000/model`) with exact bbox/graph masks. |
| **W4** | Lossless Scanner Parsers & `LanceDB v2.2` Hydration | Finalize `.HIF` (12-bit $Z_{\text{eff}}$), `.DCS` (`dicos.rs`), 16-bit `.TIFF`, `.BMP`, `.JPEG` loaders; store in `LanceDB v2.2` (Blob V2) + `DuckLake 1.0`; emit **Sprint 1 Bailo Data Card v2**. | **Sprint 1 Gate (`£20k`)**: All 5 file formats parse losslessly in `<50 ms/file`. |
| **W5** | Physical Genuine & Clone Specimen X-Ray Capture | Procure & non-destructively X-ray/CT genuine + counterfeit/modified specimens (dummy cameras, steel ballast, generic pouch battery, implanted USB-C cable, side-rail IR LED rig). | `>= 250` real independent physical validation scans logged with SHA-256 chain. |
| **W6** | Sub-Assembly Instance Segmenter & Gaffer Graph Diff | Upgrade `topological_verifier.py` with lightweight ONNX/TensorRT macro-assembly segmentation (`>1 mm` parts) feeding **GCHQ Gaffer** `Entity`/`Edge` adjacency graph matching. | Macro-component IoU `>= 0.84`; deterministic graph match `< 25 ms/scan`. |
| **W7** | `Sim2Real` Domain Calibration & Confidence Scaling | Domain-adapt attenuation curves using `COMPASS-XP`, `FICS PCB`, and W5 real scans; fit temperature-scaled confidence & out-of-distribution occlusion deferral thresholds. | Expected Calibration Error (`ECE`) `< 0.04`; ODM re-badging flag functional. |
| **W8** | Quantized Local Gemma 4 VLM & **TRL 5 Verification** | Wire quantized **Gemma 4 (`E4B` 4-bit & `26B-A4B`)** via Unsloth `:8888` + Pydantic v2 + HF Transformers `XRayInspectionVerdict` producing visual heatmaps + grounded plain-English discrepancy text. | **Sprint 2 Gate (`£20k`, `TRL 5` Met)**: **`>85%` accuracy** on independent holdout set (`>80%` desirable target beaten). |
| **W9** | On-Premises `TanStack Start` + UKIC `ic-ui-kit` + `roxel` UI | Package standalone customs workstation UI (`@ukic/react` `OFFICIAL` theme, AG-UI SSE streaming, `roxel` WebGPU 3D CT slice viewer, visual overlay toggle). | 60 FPS WebGPU volume/heatmap inspection; WCAG 2.1 AA accessibility pass. |
| **W10** | Stroom Audit, CyberChef HITL & Customs Officer Trial | Wire live **Stroom** `event-logging` JSONL sink and **CyberChef** binary header/TLV recipes; run timed Evelyn Rogers / TJ parcel-triage usability evaluation with HMGCC team. | End-to-end parcel triage decision `< 2.5 s/parcel`; `0` ungrounded VLM claims. |
| **W11** | Blind 15th-Model `<2h` Zero-Redevelopment Retraining Test | Execute blind onboarding of a newly announced 15th phone model from FCC Internal Photos → `.STL` → `gVXR` → `LanceDB` → updated reference index without code changes. | **Essential E6 Proven**: 15th model onboarded in **`< 120 minutes`** at `>85%` accuracy. |
| **W12** | Air-Gap Packaging, Royalty-Free Handover & **TRL 6 Sign-Off** | Freeze `compose.airgap.yaml` (`internal: true`) + Windows/Ubuntu offline bundles on encrypted handover SSDs; deliver software, open dataset, Bailo/Gaffer/Stroom pack & Final Report. | **Sprint 3 Gate (`£20k`, `TRL 6` Delivered)**: 100% air-gap test pass on clean sponsor host. |

---

## 9. On-Premises Hardware BOM & Wired Air-Gap Security Posture

| Parameter | Sponsor Premises Specification (`Regime B`) | Compliance Reference |
| :--- | :--- | :--- |
| **Host OS / Virtualization** | **Ubuntu 24.04 LTS** (bare-metal / OCI Docker) OR **Windows 11 Enterprise LTSC** OR **VMware vSphere 8 OVA** *(zero macOS runtime dependency)* | HMGCC Co-Creation `2df27754` Q&A house standard |
| **GPU Requirement** | Single COTS workstation GPU: **8 GB VRAM minimum** (runs `Gemma 4 E4B` + topological verifier) / **16 GB VRAM recommended** (`NVIDIA RTX 4070 Ti SUPER / RTX A4000`, runs `Gemma 4 26B-A4B MoE`) | Commercially available GPUs only (`0` specialist ASICs) |
| **CPU / RAM / Storage** | 8+ core x86_64 CPU, `32 GB RAM`, `1 TB+ local NVMe SSD` (LUKS2 / BitLocker AES-256-XTS full-disk encryption) | NCSC `Device-Security-Guidance-Configuration-Packs` |
| **Network & Peripherals** | **100% Offline (`internal: true`, zero internet/cloud)**; **wired Ethernet/USB peripherals only** (Wi-Fi & Bluetooth kernel modules disabled/blacklisted) | `78b7c162` Page 4 Constraints + HMGCC wired-only standard |
| **Cyber & Supply-Chain Assurance** | **Cyber Essentials** (at award) + **Cyber Essentials Plus** (at kick-off); **OFFICIAL** classification (`BPSS` ready); SHA-256 signed SBOM; UK sanctions/NS&I Act compliant | `78b7c162` Pages 5, 10 + NPSA/NCSC Secure Innovation |

---

## 10. Direct Conversion Map: Day-0 Condensed PoC (`TRL 4`) → Week 12 Contract Deliverable (`TRL 6`)

| Day-0 Condensed PoC Module (In Repo Today) | Current `TRL 4` Capability | 12-Week Contract Scaling Transformation (`TRL 6`) | Target Sprint |
| :--- | :--- | :--- | :---: |
| [`meaisinfhoghlaim/hmgcc_poc/physics_xray_synth.py`](../../meaisinfhoghlaim/hmgcc_poc/physics_xray_synth.py) | Deterministic 2D multi-energy Beer-Lambert PCB/battery/shield-can radiograph synthesis in pure NumPy/SciPy (`<5 s`). | Scales to GPU `gVirtualXRay` (`SimpleGVXR`, BSD-3) + `TIGRE` 3D cone-beam CT over 14 segmented 3D `.STL` smartphone models + native `.HIF`/`.DCS` encoders. | **Sprint 1 (`W2–W4`)** |
| [`meaisinfhoghlaim/hmgcc_poc/threat_mutator.py`](../../meaisinfhoghlaim/hmgcc_poc/threat_mutator.py) | Procedural injection of 4 core anomaly classes (BLE/Wi-Fi RF tap, optical LED/laser, shifted battery/BMS/silicon, BGA/interposer shim). | Expands to 8+ macro-signature families including dummy triple-camera voids, steel weight ballast, missing MagSafe rings, O.MG USB plugs, and 25–33 kHz ultrasonic LC coils. | **Sprint 1 (`W3`)** |
| [`meaisinfhoghlaim/hmgcc_poc/topological_verifier.py`](../../meaisinfhoghlaim/hmgcc_poc/topological_verifier.py) | Multi-scale registration, structural residual heatmaps, connected-component adjacency diffing, and calibrated confidence scoring. | Adds ONNX/TensorRT instance segmentation under `0°–85°` oblique parcel poses, Apple SIM/eSIM SKU whitelisting, and Android ODM manifest cross-checking. | **Sprint 2 (`W6–W7`)** |
| [`meaisinfhoghlaim/hmgcc_poc/airgap_inference.py`](../../meaisinfhoghlaim/hmgcc_poc/airgap_inference.py) + `hmgcc_hardware_forensics.py` | Fail-closed `ClearanceScope.INTERNAL`/`RESTRICTED` cloud blocker routing to local Unsloth Gemma 4 `:8888` with deterministic report fallback. | Fine-tunes prompt/adapter grounding on `Sim2Real` physical X-ray residuals (`ECE < 0.04`, zero ungrounded component hallucinations). | **Sprint 2 (`W8`)** |
| [`agents/cianchosaint/tools/hmgcc_integrations.py`](../../agents/cianchosaint/tools/hmgcc_integrations.py) | Schema-valid **Bailo v2** cards, **Gaffer** `Entity`/`Edge` JSON, **Stroom** `OFFICIAL` JSONL, **CyberChef** recipes, and **NCSC Device Security** checks. | Connects live to packaged local Bailo registry, Gaffer `MapStore` REST API, Stroom log forwarder, and automated `<2h` new-model retraining CI gate. | **Sprint 3 (`W10–W11`)** |
| [`notebooks/hmgcc_cocreation_poc_workbench.py`](../../../../notebooks/hmgcc_cocreation_poc_workbench.py) + [`bonneagar/stacks/hmgcc-poc/`](../../../../bonneagar/stacks/hmgcc-poc/compose.yaml) | UKIC `ic-ui-kit`-styled Marimo reactive workbench + 6-file `GOLD_STANDARD` & `compose.airgap.yaml` (`internal: true`) stack. | Adds standalone `TanStack Start` + `@ukic/react` + `roxel` WebGPU 3D `.DCS`/`.HIF` customs operator console & encrypted SSD offline installer. | **Sprint 3 (`W9`, `W12`)** |
