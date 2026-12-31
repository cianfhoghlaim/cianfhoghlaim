# HMGCC Co-Creation — Counterfeit Phone Finder Bid, Condensed PoC & 12-Week Delivery Package

> **Active Challenge:** HMGCC Co-Creation — *Challenge: Counterfeit phone finder* (`78b7c162_723371b5_1796036144.pdf`, OFFICIAL)  
> **Proposal Codename:** **PHOTON-TOPO** (*Physics-Guided Procedural Threat-Mutation & On-Premises Macro-Topological X-Ray Verification Engine*)  
> **Stage 1 Deadline:** **Thursday 14 January 2027** (`<= 1 Page OR 1 Slide`, Desirability rubric)  
> **Stage 2 Deadline:** **Thursday 4 February 2027** (`<= 6 Pages OR 6 Slides`, `£60,000 ex-VAT` cap, 12-week delivery via **Cranfield University**)  
> **OpenSpec Governance:** [`openspec/changes/2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1/`](../../../../openspec/changes/archive/2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1/proposal.md) (`TRL 4` Day-0 Baseline → `TRL 5` Mandatory Floor → `TRL 6` Week-12 Handover → `TRL 7` Post-Contract Operational Pilot)

---

## 1. Competition Timeline & Key Parameters (`78b7c162` Ground Truth)

| Milestone / Parameter | Official HMGCC Co-Creation Specification | PHOTON-TOPO Readiness Status |
| :--- | :--- | :--- |
| **Stage 1 Competition Opens** | Monday 7 December 2026 | Open |
| **Clarifying Questions Deadline / Published** | Tuesday 5 January 2027 / Friday 8 January 2027 *(no briefing event; email `cocreation@hmgcc.gov.uk`)* | 3 technical clarifying Qs drafted in [`STAGE1-JAN14-PITCH.md` §4.2](./STAGE1-JAN14-PITCH.md) |
| **Stage 1 Competition Closes** | **Thursday 14 January 2027** (`<= 1 page or 1 slide`, Desirability) | **Ready** — both 1-Page & 1-Slide variants in [`STAGE1-JAN14-PITCH.md`](./STAGE1-JAN14-PITCH.md) |
| **Stage 1 Outcome & Stage 2 Opens** | Friday 22 January 2027 | Ready |
| **Stage 2 Competition Closes** | **Thursday 4 February 2027** (`<= 6 pages or 6 slides`, `cocreation@hmgcc.gov.uk`) | **Ready** — 6-page-budgeted proposal + W1–W12 spec in [`STAGE2-12-WEEK-SPECIFICATION.md`](./STAGE2-12-WEEK-SPECIFICATION.md) |
| **Stage 2 Outcome Notification** | Thursday 11 February 2027 | Scheduled |
| **Pitch Day (Milton Keynes, 20-min + Q&A)** | Tuesday 2 March 2027 *(Final funding decision: Wednesday 3 March 2027)* | Live offline demo (`run_hmgcc_poc_demo.py` + Marimo `ic-ui-kit` workbench) ready |
| **Commercial Onboarding (1h MS Teams)** | Friday 5 March 2027 *(contracted via **Cranfield University**)* | ADR-004 Option C `Apache-2.0` / royalty-free carve-out ready |
| **Target 12-Week Project Kick-Off** | **Friday 19 March 2027** (`£60,000 ex-VAT` fixed firm-price, 3 × 4-week Agile sprints) | W1–W12 sprint plan, BOM, and `TRL 4 → TRL 6` gates locked |

---

## 2. Complete Package Navigation Index

### 2.1 Bid, Architecture & IP/TRL Governance Documents (This Directory)

| Document | Purpose & Contents |
| :--- | :--- |
| **[`STAGE1-JAN14-PITCH.md`](./STAGE1-JAN14-PITCH.md)** | Submission-ready **1-Page Executive Pitch** + **1-Slide Visual Blueprint** for 14 January 2027, pre-Jan-5 clarifying questions, and Stage 1 Desirability self-audit. |
| **[`STAGE2-12-WEEK-SPECIFICATION.md`](./STAGE2-12-WEEK-SPECIFICATION.md)** | **Part A**: Strictly 6-page-budgeted Stage 2 Technical & Commercial Proposal (`£60,000 ex-VAT`). **Part B**: Granular `W1–W12` work packages, 14-model cohort, hardware BOM, wired air-gap/CE+ posture, and Condensed PoC → Week 12 conversion map. |
| **[`ARCHITECTURE-AND-OSS-INTEGRATION.md`](./ARCHITECTURE-AND-OSS-INTEGRATION.md)** | Polychromatic Beer-Lambert / `gVirtualXRay` synthesis, 0.5–2.0 mm freight-scanner physics, macro-topological graph verification, local `Unsloth Gemma 4` + Pydantic v2 + HF Transformers zero-egress firewall, `DuckLake 1.0` / `LanceDB v2.2`, dual-mode Bonneagar stacks, and all **6 HMGCC/GCHQ/UKIC OSS integrations**. |
| **[`IP-LICENSING-AND-TRL-EVIDENCE.md`](./IP-LICENSING-AND-TRL-EVIDENCE.md)** | Cranfield University commercial IP alignment, **ADR-004 Option C** surgical `Apache-2.0` deliverable carve-out vs `BUSL-1.1 v2` core boundary, `deliverable_to_hmgcc=True` vs `False` dataset firewall, and UKRI/STFC `TRL 4 → TRL 7` evidence matrix. |

### 2.2 Corpus Research Syntheses & Códeolas Upstream Catalog

| Corpus Reference Document | Synthesized Ground-Truth Sources (`stedding/hmgcc/` — Read-Only Offline Extraction) |
| :--- | :--- |
| **[`corpus/00-INDEX-AND-CROSS-CHALLENGE-MATRIX.md`](./corpus/00-INDEX-AND-CROSS-CHALLENGE-MATRIX.md)** | Master index comparing all 4 official HMGCC Co-Creation briefs (`78b7c162`, `4b8684bb`, `2df27754`, `a176bba9`), UKRI/STFC TRL rules, and reusable sovereign architectural patterns. |
| **[`corpus/01-OFFICIAL-CHALLENGE-BRIEFS.md`](./corpus/01-OFFICIAL-CHALLENGE-BRIEFS.md)** | Clause-by-clause breakdown of *Counterfeit phone finder* (`78b7c162`), *Smart personal assistant for security researchers* (`4b8684bb` + 40-page `2df27754` Q&A), and *Defence wargaming audio* (`a176bba9`). |
| **[`corpus/02-COUNTERFEIT-PHONE-XRAY-AND-INDUSTRIAL-DATA.md`](./corpus/02-COUNTERFEIT-PHONE-XRAY-AND-INDUSTRIAL-DATA.md)** | Synthesis of *Counterfeit Phone X-Ray Datasets.pdf* (32 pp) + *Industrial Data Sources for Project.pdf*, dataset licensing table (`COMPASS-XP` / `FICS` / `gVXR` vs `CC BY-NC` `HiXray` / `PIDray`), and optical vs ultrasonic hardware physics. |
| **[`corpus/03-AI-PIPELINE-AND-OPEN-SOURCE-MODELS.md`](./corpus/03-AI-PIPELINE-AND-OPEN-SOURCE-MODELS.md)** | Synthesis of *AI Pipeline Adaptation for Co-Creation Bid.pdf* + *Hugging Face & Open Source Models.pdf* (`Gemma 4` Apache-2.0, `Qwen 3.6`, `Pydantic v2 + HF Transformers`, `CocoIndex 1.4`). |
| **[`corpus/04-HMGCC-OSS-AND-INFRA-TOOLING.md`](./corpus/04-HMGCC-OSS-AND-INFRA-TOOLING.md)** | Synthesis of *Open Source Integration for HMGCC.pdf* + *Data Infrastructure Tool Analysis.pdf* + *Research Komodo.do and Pangolin.net Features.pdf* + audit of `Bailo`, `Gaffer`, `Stroom`, `CyberChef`, `ic-ui-kit`, and `Device-Security-Guidance-Configuration-Packs`. |
| **[`packages/codeolas/catalog/hmgcc_cocreation.yaml`](../../../../packages/codeolas/catalog/hmgcc_cocreation.yaml)** | Códeolas upstream change-tracking catalog for the 6 public HMGCC/GCHQ/UKIC OSS repositories and HMGCC Co-Creation programme endpoints. |

### 2.3 Condensed PoC Implementation, OSS Adapters, Infrastructure & OpenSpec Governance

| Surface | Repository Path | Description |
| :--- | :--- | :--- |
| **Condensed PoC Core Engine** | [`sruth/cianchosaint/meaisinfhoghlaim/hmgcc_poc/`](../../meaisinfhoghlaim/hmgcc_poc/__init__.py) | `physics_xray_synth.py`, `threat_mutator.py`, `topological_verifier.py`, `airgap_inference.py`, `models.py` (`<5 s` deterministic offline execution). |
| **Typed Pydantic v2 + HF Transformers Contracts** | `schemas_src/sruth/cianchosaint/processing/hmgcc_hardware_forensics.py` | `HardwareComponentNode`, `CovertImplantFinding`, `XRayInspectionVerdict`, `DatasetProvenanceAttestation`, `TwelveWeekReadinessScorecard`. |
| **HMGCC / GCHQ OSS Bridge** | [`sruth/cianchosaint/agents/cianchosaint/tools/hmgcc_integrations.py`](../../agents/cianchosaint/tools/hmgcc_integrations.py) | Typed adapters for **Bailo v2**, **Gaffer**, **Stroom**, **CyberChef**, and **NCSC/HMGCC Device Security Guidance**. |
| **DLT & CocoIndex 1.4 Flows** | [`sruth/cianchosaint/dlt_sources/hardware_forensics/`](../../dlt_sources/hardware_forensics/hmgcc_counterfeit_phone_ontology.py) · [`dlt_sources/british_isles/hmgcc/`](../../../../dlt_sources/british_isles/hmgcc/__init__.py) · [`cocoindex_flows/british_isles/hmgcc/flows.py`](../../../../cocoindex_flows/british_isles/hmgcc/flows.py) | Royalty-free dataset licensing ontology, implant signature taxonomy, Co-Creation challenge catalog, and incremental hybrid vector/FTS indexing. |
| **Bonneagar Stacks** | [`bonneagar/stacks/bailo/`](../../../../bonneagar/stacks/bailo/compose.yaml) · [`bonneagar/stacks/gaffer/`](../../../../bonneagar/stacks/gaffer/compose.yaml) · [`bonneagar/stacks/hmgcc-poc/`](../../../../bonneagar/stacks/hmgcc-poc/compose.yaml) | 6-file `GOLD_STANDARD` sovereign enclave stacks + `compose.airgap.yaml` (`internal: true` zero-egress wired HMGCC appliance). |
| **CLI Demo & Marimo UI** | [`sruth/cianchosaint/scripts/run_hmgcc_poc_demo.py`](../../scripts/run_hmgcc_poc_demo.py) · [`notebooks/hmgcc_cocreation_poc_workbench.py`](../../../../notebooks/hmgcc_cocreation_poc_workbench.py) | Reproducible end-to-end benchmark runner (`3.21 s` E2E, `F1=1.0000`, `31.13 ms/scan`; outputs strictly to gitignored `stedding/hmgcc_poc_artifacts/`) and 5-tab UKIC `ic-ui-kit` analyst workbench. |
| **OpenSpec v2.3 Change** | [`openspec/changes/2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1/`](../../../../openspec/changes/archive/2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1/proposal.md) | `proposal.md`, `design.md`, `tasks.md`, and `specs/hmgcc-cocreation-poc-and-bid/spec.md` (`openspec validate --strict` verified). |

---

## 3. Reproducible Verification & Demo Quick-Start

Run all commands from `/Users/cianmacandeisigh/dev/cianfhoghlaim` (100% offline-capable; zero cloud API keys required):

```bash
# 1. Validate OpenSpec v2.3 change strictly
openspec validate 2026-12-26-hmgcc-cocreation-jan14-poc-and-bid-v1 --strict

# 2. Run Condensed PoC physics, topological verification, OSS adapter & guardrail test suites
uv run --no-sync pytest \
  sruth/cianchosaint/tests/hmgcc_poc \
  sruth/cianchosaint/tests/test_hmgcc_oss_integrations.py \
  sruth/cianchosaint/tests/test_hmgcc_poc_workbench.py \
  sruth/cianchosaint/tests/test_statutory_and_h3_guardrails.py -q

# 3. Execute deterministic end-to-end PoC benchmark & HMGCC OSS handover bundle export
uv run --no-sync python sruth/cianchosaint/scripts/run_hmgcc_poc_demo.py \
  --output-dir /Users/cianmacandeisigh/dev/stedding/hmgcc_poc_artifacts

# 4. Validate UKIC ic-ui-kit Marimo analyst workbench cell DAG & OSINT licence lint
uv run --no-sync marimo check notebooks/hmgcc_cocreation_poc_workbench.py
python3 sruth/cianchosaint/scripts/lint_license.py
```

---

## 4. Master Conversion Checklist: Condensed PoC (`TRL 4`) → 12-Week Contract Deliverable (`TRL 6`)

- [x] **Gate 0 — Day-0 Condensed PoC & Jan 14 Stage 1 Readiness (`TRL 4`, Completed)**:
  - Polychromatic Beer-Lambert synthetic X-ray generator (`12` models / `5` OEMs, `HIF`/`JPEG`/`TIFF`/`BMP`/`PNG` round-trip), 4-class macro-implant mutator, topological graph verifier (`60`-scan benchmark: `100.00%` make/model accuracy, `F1=1.0000`, `FPR=0.0000`, `IoU=0.8740`, `31.13 ms/scan`, `3.21 s` full E2E), fail-closed `deliverable_to_hmgcc=True` IP gate, local Gemma 4 zero-egress wrapper, Bailo/Gaffer (`40` elements)/Stroom (`OFFICIAL` `v4.2`)/CyberChef/Device-Security (`8/8`) exporters, `compose.airgap.yaml`, UKIC `ic-ui-kit` Marimo workbench, and 1-page Stage 1 pitch validated.
- [ ] **Gate 1 — Pre-Submission & Stage 1 / Stage 2 Portal Actions (`Jan – Mar 2027`)**:
  - Submit 3 clarifying questions (`.HIF` sample files, Sprint 2 tunnel beamtime, Ubuntu/Windows/vSphere packaging preference) to `cocreation@hmgcc.gov.uk` by **5 January 2027**.
  - Upload 1-page Stage 1 pitch (`STAGE1-JAN14-PITCH.md` Variant A or B) by **14 January 2027**; submit 6-page Stage 2 proposal (`STAGE2-12-WEEK-SPECIFICATION.md` Part A) by **4 February 2027**; deliver 20-minute live PoC demo at Milton Keynes Pitch Day on **2 March 2027**; attend Cranfield onboarding call on **5 March 2027**.
- [ ] **Gate 2 — Sprint 1 (`W1–W4`, `19 Mar – 16 Apr 2027`): Multi-Format Scanner Loaders & 28k Royalty-Free `gVXR` Corpus**:
  - Build segmented 3D `.STL` assemblies for all 14 models across 5 OEMs/ODMs from FCC post-180d photos, OEM specs, and Fairphone schematics; generate 28,000+ GPU `gVirtualXRay` + `TIGRE` 2D/3D scans; ship lossless `.HIF`, `.DCS` (`dicos.rs`), 16-bit `.TIFF`, `.BMP`, `.JPEG` loaders into `LanceDB v2.2` (Blob V2) with Bailo Data Card v2 sign-off.
- [ ] **Gate 3 — Sprint 2 (`W5–W8`, `17 Apr – 14 May 2027`): Physical `Sim2Real` Calibration & Mandatory `TRL 5` Milestone**:
  - Scan physical genuine & counterfeit/modified handset specimens; calibrate `Sim2Real` attenuation & temperature-scaled confidence (`ECE < 0.04`); verify **`>85%` accuracy** on independent holdout validation scans with local quantized Gemma 4 visual+text explanations.
- [ ] **Gate 4 — Sprint 3 (`W9–W12`, `15 May – 11 Jun 2027`): Air-Gap Customs Console, `<2h` Retraining & `TRL 6` Handover**:
  - Package standalone `TanStack Start` + `@ukic/react` + `roxel` WebGPU 3D customs workstation; pass blind `<2h` 15th-model onboarding test; deliver ADR-004 Option C `Apache-2.0` software appliance, royalty-free open dataset archive, Bailo/Gaffer/Stroom compliance bundle, and Final Technical Report on encrypted SSD media.
