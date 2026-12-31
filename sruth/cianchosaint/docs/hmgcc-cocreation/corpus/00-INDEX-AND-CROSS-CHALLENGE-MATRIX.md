# 00 — HMGCC Co-Creation Research Corpus Index & Cross-Challenge Matrix

> **Protective Marking Context:** Synthesised from official HMGCC Co-Creation `OFFICIAL` competition briefs, UKRI/STFC Technology Readiness Level guidance, deep-research architectural studies, and open-source UK Intelligence Community (UKIC / GCHQ / MI6 / NCSC) repositories inspected locally from `stedding/hmgcc/` under zero-cloud-egress rules.
>
> **Active Bid Target:** **HMGCC Co-Creation — Counterfeit phone finder** (`78b7c162_723371b5_1796036144.pdf`) · **Stage 1 Deadline:** Thursday **14 January 2027** (1 page / 1 slide) · **Stage 2 Deadline:** Thursday **4 February 2027** (6 pages / 6 slides) · **Budget Ceiling:** **£60,000 (ex VAT)** · **Duration:** **12 weeks** · **TRL Floor:** **TRL 5** (targeting **TRL 6**).

---

## 1. Corpus Document Map

| Corpus Reference | Scope & Synthesised Primary Sources | Primary Consumers |
|:--|:--|:--|
| **[00-INDEX-AND-CROSS-CHALLENGE-MATRIX.md](./00-INDEX-AND-CROSS-CHALLENGE-MATRIX.md)** | Master manifest of all 18 `stedding/hmgcc` artefacts (11 PDFs + 1 UKRI TRL Markdown + 6 UKIC/HMGCC OSS repos), 4-document cross-challenge comparison matrix, UKRI TRL 1–9 governance mapping, and reusable sovereign platform invariants. | All bid, architecture, PoC, and verification streams |
| **[01-OFFICIAL-CHALLENGE-BRIEFS.md](./01-OFFICIAL-CHALLENGE-BRIEFS.md)** | Verbatim clause-by-clause breakdown of `78b7c162_723371b5_1796036144.pdf` (*Counterfeit phone finder*), `4b8684bb_03e2305e_1772801328.pdf` (*Smart personal assistant for security researchers*), `2df27754_aa669c80_1777361117.pdf` (114 official Clarification Q&As), `a176bba9_de078709_1777299087.pdf` (*Automated audio capture and transcription for Defence wargaming*), and `Eligibility of technology readiness levels (TRL).md`. | Stage 1 / Stage 2 bid compliance, scope & rubric scoring |
| **[02-COUNTERFEIT-PHONE-XRAY-AND-INDUSTRIAL-DATA.md](./02-COUNTERFEIT-PHONE-XRAY-AND-INDUSTRIAL-DATA.md)** | Synthesis of `Counterfeit Phone X-Ray Datasets.pdf` (32 pp) and `Industrial%20Data%20Sources%20for%20Project.pdf.pdf` (15 pp): freight scanner physics (`.HIF`, `DICOS`), strict `deliverable_to_hmgcc` royalty-free vs academic non-commercial IP partition, counterfeit/implant/optical/ultrasonic anomaly signatures, Apple vs Android/ODM variance, FCC 180-day `KDB 726920` rule, ICS manuals, and British-Isles HTR datasets. | PoC physics simulator, threat mutator, DLT ontology & IP attestation |
| **[03-AI-PIPELINE-AND-OPEN-SOURCE-MODELS.md](./03-AI-PIPELINE-AND-OPEN-SOURCE-MODELS.md)** | Synthesis of `AI%20Pipeline%20Adaptation%20for%20Co-Creation%20Bid.pdf.pdf` (14 pp) and `Hugging%20Face%20&%20Open%20Source%20Models.pdf.pdf` (14 pp): 2026 open-weight VLM/LLM benchmarks (`Gemma 4` Apache-2.0, `Qwen 3.6`, `GLM-5`, `Bria FIBO`), Hugging Face Kernel Hub, Unsloth Dynamic 2.0 Quants & Vision RL (`GRPO`), mapped to our canonical 3-tier Gemini 4 / local Unsloth Gemma 4 + Pydantic v2 + HF Transformers + CocoIndex 1.4 stack. | Air-gap inference wrapper, Pydantic v2 + HF Transformers contracts, CocoIndex flows & 12-week plan |
| **[04-HMGCC-OSS-AND-INFRA-TOOLING.md](./04-HMGCC-OSS-AND-INFRA-TOOLING.md)** | Synthesis of `Open%20Source%20Integration%20for%20HMGCC.pdf.pdf` (13 pp), `Data%20Infrastructure%20Tool%20Analysis.pdf.pdf` (15 pp), `Research%20Komodo.do%20and%20Pangolin.net%20Features.pdf.pdf` (14 pp), and source-level inspection of `Bailo`, `Gaffer`, `stroom`, `CyberChef`, `ic-ui-kit`, and `Device-Security-Guidance-Configuration-Packs`. | HMGCC OSS adapters, Marimo ICDS workbench, DuckLake/LanceDB v2.2 & Bonneagar stacks |

**Companion Governance & Catalog References:**
- UKRI/STFC TRL compliance framework: [TRL-COMPLIANCE.md](../../TRL-COMPLIANCE.md)
- Cianchosaint vertical routing & security boundaries: [AGENTS.md](../../../AGENTS.md)
- Códeolas upstream tracker catalog: [hmgcc_cocreation.yaml](../../../../../packages/codeolas/catalog/hmgcc_cocreation.yaml)

---

## 2. Complete Inventory of the 18 Local `stedding/hmgcc` Source Artefacts

All 18 items in `stedding/hmgcc/` were parsed locally offline (zero cloud upload, zero mutation of `stedding/`):

| # | Local Artefact (`stedding/hmgcc/`) | Type & Extent | Origin / Licence | Target Synthesis Doc |
|--:|:--|:--|:--|:--|
| 1 | `78b7c162_723371b5_1796036144.pdf` | Official PDF (10 pp, `2026-11-27`) | HMGCC Co-Creation (`OFFICIAL`) — *Counterfeit phone finder* | [01-OFFICIAL-CHALLENGE-BRIEFS.md](./01-OFFICIAL-CHALLENGE-BRIEFS.md) |
| 2 | `4b8684bb_03e2305e_1772801328.pdf` | Official PDF (10 pp, `2026-03-04`) | HMGCC Co-Creation (`OFFICIAL`) — *Smart personal assistant for security researchers* | [01-OFFICIAL-CHALLENGE-BRIEFS.md](./01-OFFICIAL-CHALLENGE-BRIEFS.md) |
| 3 | `2df27754_aa669c80_1777361117.pdf` | Official PDF (40 pp, `2026-04-24`) | HMGCC Co-Creation (`OFFICIAL`) — *Smart personal assistant Clarification Q&A (114 Qs)* | [01-OFFICIAL-CHALLENGE-BRIEFS.md](./01-OFFICIAL-CHALLENGE-BRIEFS.md) |
| 4 | `a176bba9_de078709_1777299087.pdf` | Official PDF (11 pp, `2026-04-27`) | HMGCC Co-Creation + jHub/MoD (`OFFICIAL`) — *Automated audio capture and transcription for Defence wargaming* | [01-OFFICIAL-CHALLENGE-BRIEFS.md](./01-OFFICIAL-CHALLENGE-BRIEFS.md) |
| 5 | `Eligibility of technology readiness levels (TRL).md` | Clipping MD (1.8 KB, `2025-05-12`) | UKRI / STFC Official TRL 1–9 Definitions | [01-OFFICIAL-CHALLENGE-BRIEFS.md](./01-OFFICIAL-CHALLENGE-BRIEFS.md) |
| 6 | `Counterfeit Phone X-Ray Datasets.pdf` | Deep Research PDF (32 pp, 159 refs) | Internal Deep Research — X-Ray datasets, `.HIF`/`DICOS`, implants & OEM CAD | [02-COUNTERFEIT-PHONE-XRAY-AND-INDUSTRIAL-DATA.md](./02-COUNTERFEIT-PHONE-XRAY-AND-INDUSTRIAL-DATA.md) |
| 7 | `Industrial%20Data%20Sources%20for%20Project.pdf.pdf` | Deep Research PDF (15 pp, 89 refs) | Internal Deep Research — ICS manuals, CV/ICS datasets & British-Isles HTR | [02-COUNTERFEIT-PHONE-XRAY-AND-INDUSTRIAL-DATA.md](./02-COUNTERFEIT-PHONE-XRAY-AND-INDUSTRIAL-DATA.md) |
| 8 | `AI%20Pipeline%20Adaptation%20for%20Co-Creation%20Bid.pdf.pdf` | Deep Research PDF (14 pp, 33 refs) | Internal Deep Research — Air-gapped `sruth` pipeline, DuckLake, Lance Blob V2, Vision RL | [03-AI-PIPELINE-AND-OPEN-SOURCE-MODELS.md](./03-AI-PIPELINE-AND-OPEN-SOURCE-MODELS.md) |
| 9 | `Hugging%20Face%20&%20Open%20Source%20Models.pdf.pdf` | Deep Research PDF (14 pp, 37 refs) | Internal Deep Research — HF Kernel Hub, Qwen 3.6, Gemma 4, GLM-5, Bria FIBO | [03-AI-PIPELINE-AND-OPEN-SOURCE-MODELS.md](./03-AI-PIPELINE-AND-OPEN-SOURCE-MODELS.md) |
| 10 | `Open%20Source%20Integration%20for%20HMGCC.pdf.pdf` | Deep Research PDF (13 pp, 39 refs) | Internal Deep Research — TanStack Start, TanStack DB, `ic-ui-kit`, AG-UI, CopilotKit v1.50 | [04-HMGCC-OSS-AND-INFRA-TOOLING.md](./04-HMGCC-OSS-AND-INFRA-TOOLING.md) |
| 11 | `Data%20Infrastructure%20Tool%20Analysis.pdf.pdf` | Deep Research PDF (15 pp, 44 refs) | Internal Deep Research — LanceDB v2.2, `dlt` AI Workbench, DuckDB 1.5/DuckLake 1.0, PG 18/19, Lakekeeper | [04-HMGCC-OSS-AND-INFRA-TOOLING.md](./04-HMGCC-OSS-AND-INFRA-TOOLING.md) |
| 12 | `Research%20Komodo.do%20and%20Pangolin.net%20Features.pdf.pdf` | Deep Research PDF (14 pp, 32 refs) | Internal Deep Research — Komodo v2.0–2.1.2 PKI/Swarm & Pangolin v1.16–1.18 WireGuard ZTNA | [04-HMGCC-OSS-AND-INFRA-TOOLING.md](./04-HMGCC-OSS-AND-INFRA-TOOLING.md) |
| 13 | `Bailo/` | Cloned OSS Repo (Node/TS + React + Py) | `gchq/Bailo` — Crown Copyright, **Apache-2.0** | [04-HMGCC-OSS-AND-INFRA-TOOLING.md](./04-HMGCC-OSS-AND-INFRA-TOOLING.md) |
| 14 | `CyberChef/` | Cloned OSS Repo (475 `.mjs` ops) | `gchq/CyberChef` — Crown Copyright, **Apache-2.0** | [04-HMGCC-OSS-AND-INFRA-TOOLING.md](./04-HMGCC-OSS-AND-INFRA-TOOLING.md) |
| 15 | `Device-Security-Guidance-Configuration-Packs/` | Cloned OSS Repo (Win/Android/ChromeOS/iOS) | `ukncsc/Device-Security-Guidance-Configuration-Packs` — Crown Copyright 2025, **Apache-2.0** | [04-HMGCC-OSS-AND-INFRA-TOOLING.md](./04-HMGCC-OSS-AND-INFRA-TOOLING.md) |
| 16 | `Gaffer/` | Cloned OSS Repo (Java Maven `2.3.3-SNAPSHOT`) | `gchq/Gaffer` (`gaffer2`, archived upstream) — Crown Copyright, **Apache-2.0** | [04-HMGCC-OSS-AND-INFRA-TOOLING.md](./04-HMGCC-OSS-AND-INFRA-TOOLING.md) |
| 17 | `ic-ui-kit/` | Cloned OSS Repo (70 StencilJS + React components) | `mi6/ic-ui-kit` (MI6 + GCHQ + MI5 + HMGCC) — **MIT** (code) / **OGL v3.0** (docs) | [04-HMGCC-OSS-AND-INFRA-TOOLING.md](./04-HMGCC-OSS-AND-INFRA-TOOLING.md) |
| 18 | `stroom/` | Cloned OSS Repo (60 Gradle modules, v7.10/7.11) | `gchq/stroom` — Crown Copyright, **Apache-2.0** | [04-HMGCC-OSS-AND-INFRA-TOOLING.md](./04-HMGCC-OSS-AND-INFRA-TOOLING.md) |

---

## 3. Cross-Challenge Comparison Matrix (All Official HMGCC Co-Creation Documents)

Comparing the active **January 14, 2027** challenge against HMGCC Co-Creation's earlier 2026 challenges reveals both the **exact contractual invariants** of the Co-Creation programme and the **unwritten operational preferences** confirmed by HMGCC engineers across 114 official Q&A answers:

| Dimension | **Challenge A (ACTIVE BID): Counterfeit phone finder** (`78b7c162`) | **Challenge B: Smart personal assistant for security researchers** (`4b8684bb` + `2df27754` Q&A) | **Challenge C: Automated audio capture & transcription for Defence wargaming** (`a176bba9`) |
|:--|:--|:--|:--|
| **Sponsors & Contracting Body** | HMGCC Co-Creation (HMGCC + Dstl partnership); commercial contract via **Cranfield University** | HMGCC Co-Creation (HMGCC + Dstl); commercial contract via **Cranfield University** | HMGCC Co-Creation + **jHub** (UK Defence Cyber & Specialist Operations Command / MoD); via **Cranfield University** |
| **Competition Structure** | **Two-Stage Gate**: Stage 1 (1-page/1-slide pitch) -> Feedback -> Stage 2 (6-page/6-slide full proposal) -> Pitch Day | Single written gate (6-page/6-slide proposal) + Briefing Call + 114 published Q&As -> Pitch Day | Single written gate (6-page/6-slide proposal) + Briefing Call -> Pitch Day |
| **Key Deadlines** | Opens **7 Dec 2026** · Qs **5 Jan 2027** · **Stage 1: 14 Jan 2027** · Stage 2 opens **22 Jan 2027** · **Stage 2: 4 Feb 2027** · Pitch **2 Mar 2027** · Kick-off **19 Mar 2027** | Opens **16 Mar 2026** · Qs **17 Apr 2026** · Closes **7 May 2026** · Pitch **2 Jun 2026** · Kick-off **Jul 2026** | Opens **11 May 2026** · Qs **1 Jun 2026** · Closes **11 Jun 2026** · Pitch **1 Jul 2026** · Kick-off **Aug 2026** |
| **Budget & Commercial Basis** | **Up to £60,000 (ex VAT)** covering time, materials, overheads & indirect costs (not grant funding; ~2 winners funded) | **Up to £60,000 (ex VAT)** fixed, firm-price contract; invoiced per sprint milestone (Q4, Q94); consortium via single lead (Q1) | **Up to £60,000 (ex VAT)** covering hardware + software, time, materials, overheads & indirect costs (~2 winners funded) |
| **Duration & Sprint Cadence** | **12 weeks** (Agile by default with HMGCC in-house delivery managers) | **12 weeks** — HMGCC standard is **3 × 4-week sprints** with SME input at Sprint Planning & Review (Q29, Q30, Q46) | **12 weeks** (Agile by default with HMGCC delivery managers & MoD sponsors) |
| **Minimum TRL Target** | **Minimum TRL 5** (*basic validation in a relevant environment*); exceeding TRL 5 scored positively | **Minimum TRL 6** (*model or prototype demonstration in a relevant environment* — air-gapped laptop on test data, Q73) | **Minimum TRL 6** (full hardware + software prototype demonstrated in relevant wargame environment) |
| **Page / Slide Limits** | **Stage 1: Max 1 page OR 1 slide** · **Stage 2: Max 6 pages OR 6 slides** (excludes title, refs, CVs, org profile) | **Max 6 pages OR 6 slides** (diagrams, tables, images & risk logs COUNT inside the 6 pages, Q6/Q96) | **Max 6 pages OR 6 slides** (hard stop-reading rule; excludes title, refs, CVs, org profile) |
| **Operational Persona & Use Case** | **Evelyn Rogers** (customs officer at high-throughput mail/freight hub) + **TJ** (technical lead) screening conveyor X-ray parcels | **Alicia** (ICS security researcher tearing down an offline additive manufacturing machine for classified parts) | **Colonel Spencer** & **Major Patel** running a 60-person *Camberley Kriegsspiel* Blue/Red/Umpire wargame |
| **Core Technical Mandate** | Identify mobile phone make/model (`>=6` essential / `12` desirable across `>=3`/`>=4` OEMs, `>80%` val accuracy) + flag counterfeit/modified anomalies from 2D/3D X-rays | Multimodal offline indexing (PDFs, schematics, teardowns, handwritten overlays), grounded Q&A, multi-week query memory, cultural bias alerts | Continuous 12h capture across `>=18` simultaneous speakers / `60` players, real-time streaming transcription, role tagging, `.odt` + raw export, NL query |
| **Cloud vs Air-Gap Rule** | Cloud allowed during R&D, **strictly on-premises with zero public cloud access at handover** | **100% offline from first use** (no runtime cloud frontier LLMs, Q43/Q72); offline public pre-enrichment tolerable (Q41/Q61) | **100% offline classified environment**; **all microphones & compute MUST be wired (zero Bluetooth/wireless)** |
| **Target Hardware & OS** | On-premises sponsor hardware; multi-format scanner support (`HIF`, `JPEG`, `TIFF`, `BMP` + lossless/CT) | **Windows 11 or Ubuntu** (**no macOS**, Q100); 4–8 GB VRAM laptop OR self-hosted `>=70B` OpenAI-API endpoint / vSphere (Q2, Q8, Q57) | **Commercially available GPUs (COTS)** (no specialized ASICs) + discreet wired microphone array portable across rooms |
| **Explainability & Uncertainty** | Calibrated **confidence score** + **visual explanation** (heatmap / component overlay) + desirable **text + visual** | Grounded citations, confidence score, multiple hypotheses on ambiguity, explicit **"Not enough information"** deferral (Q53, Q83) | Per-utterance transcription & speaker-ID **confidence scores** + live real-time reviewer correction UI |
| **IP & Dataset Handover** | Provider retains exclusive project IP (Authority gets non-exclusive royalty-free licence) + **training dataset handed over in open format with royalty-free internal-use licence** | Provider retains exclusive project IP (Authority gets non-exclusive royalty-free licence); no OSS licence restrictions (Q32); HMGCC test outputs stay with HMGCC (Q109) | Provider retains exclusive project IP (Authority gets non-exclusive royalty-free licence); hardware + software prototype delivered to MoD |
| **Security & Cyber Posture** | `OFFICIAL` (optional BPSS); UK sanctions/embargoes; NS&I Act + NPSA/NCSC Trusted Research & Secure Innovation | `OFFICIAL` (optional BPSS); auditable dependency tree preferred over compiled-only binary (Q60); cryptographic offline update path (Q13) | `OFFICIAL` (optional BPSS); **Cyber Essentials prior to award & Cyber Essentials Plus prior to kick-off**; GDPR & PII anonymisation |
| **Evaluation Rubric** | **Stage 1:** Desirability (Fit, Gov/Dual-Use, Ambition) · **Stage 2:** Feasibility, Desirability, Viability, Budget | Scored `1–5` across **Feasibility**, **Desirability**, **Viability**, and **Budget** + 20-min Pitch Day | Scored `1–5` across **Feasibility**, **Desirability**, **Viability**, and **Budget** + 20-min Pitch Day |

---

## 4. Reusable Sovereign Platform Patterns Across All HMGCC Challenges

Rather than building throwaway vertical point-solutions, `sruth/cianchosaint` satisfies HMGCC Co-Creation's recurring architectural demands through **seven shared platform invariants**:

```mermaid
flowchart LR
  subgraph ZoneA["Zone A: Public / Permissive R&D Pre-Enrichment"]
    CAD["OEM Specs + FCC KDB 726920 + Fairphone Schematics"]
    GVXR["Physics Synthesis (gVirtualXRay BSD-3 / Beer-Lambert)"]
    DLT["Declarative dlt Arrow + dlt+ Cache Quarantine"]
  end

  subgraph ZoneB["Zone B: Sovereign Air-Gapped On-Premises Enclave (Zero Cloud Egress)"]
    LAKE["Embedded DuckLake 1.0 + LanceDB v2.2 (Blob V2)"]
    TOPO["Macro-Topological Verifier + Pydantic v2 + HF Transformers Typed Schemas"]
    GEMMA["Local Unsloth Gemma 4 (E4B / 26B-A4B, Apache-2.0, :8888)"]
    OSS["HMGCC OSS Handover: Bailo v2 + Gaffer + Stroom + CyberChef + NCSC DSG"]
    UI["Analyst Workbench: UKIC ic-ui-kit + OFFICIAL Banner + HITL Gate"]
  end

  CAD --> GVXR --> DLT --> LAKE
  LAKE --> TOPO --> GEMMA --> OSS --> UI
```

1. **Zone A / Zone B Air-Gap Separation (`ClearanceScope`):** Pre-deployment open-source enrichment and synthetic CAD-to-X-ray generation (`Zone A`) are cleanly decoupled from the delivered `Zone B` on-premises runtime (`ClearanceScope.INTERNAL` / `RESTRICTED`), which fails closed against any external HTTP/cloud call and runs on Ubuntu/Windows/vSphere or `compose.airgap.yaml` (`internal: true`).
2. **Strict Royalty-Free Deliverable IP Gate (`deliverable_to_hmgcc`):** Every dataset record carries machine-enforced licence provenance so `CC BY-NC` / academic baggage benchmarks (`HiXray`, `LDXray`, `PIDray`, `SIXray`, `Glimpse`, `iFixit`, `Bria FIBO`) are isolated to `deliverable_to_hmgcc=False` benchmark validation, while handed-over training corpora (`gVirtualXRay` BSD-3 synthetic radiographs, `COMPASS-XP` CC-BY-4.0, `FICS PCB X-ray` CC-BY-4.0) are 100% royalty-free (`deliverable_to_hmgcc=True`).
3. **Rapid Re-Indexing & Declarative Onboarding Over Heavy Retraining:** Matching HMGCC's `Counterfeit phone finder` Essential Requirement #6 (*"add more phone models without major redevelopment"*) and Q62 from `2df27754` (*"updated quickly and cheaply through re-indexing"*), onboarding a new phone SKU requires only dropping a permissive `.STL`/ECAD baseline into the declarative `dlt` + `CocoIndex 1.4` pipeline.
4. **Calibrated Confidence, Visual Grounding & Honest Abstention:** Combining deterministic Macro-Topological residual heatmaps with schema-constrained Pydantic v2 + HF Transformers outputs (`XRayInspectionVerdict`) and local Apache-2.0 `Gemma 4` (`1000×1000` native bounding-box grounding + USM audio encoder for future wargaming transfer) delivers visual + textual explanations and explicit low-confidence deferral rather than black-box guesses.
5. **Embedded Zero-Copy Multimodal Storage:** `DuckDB 1.5` + `DuckLake 1.0` (ACID SQL metadata + snapshot time-travel) paired with `LanceDB v2.2` (`Blob V2` inline/packed/dedicated binary storage) eliminates JVM/cloud overhead on a single workstation while surviving unexpected field power cycles (Q63).
6. **First-Class UKIC / GCHQ / NCSC Open-Source Interoperability:** Native adapters for **Bailo** (Model/Data Cards), **Gaffer** (`Entity`/`Edge` component topology graphs), **Stroom** (`OFFICIAL` audit event JSONL), **CyberChef** (HITL-gated descriptor recipes), **MI6/HMGCC `ic-ui-kit`** (`<ic-classification-banner classification="official">`), and **NCSC Device Security Guidance** reduce cognitive friction for HMGCC evaluators in Milton Keynes.
7. **Conservative UKRI / STFC TRL Progression:** Every deliverable maps directly to the 9 verbatim UKRI/STFC TRL definitions ([TRL-COMPLIANCE.md](../../TRL-COMPLIANCE.md)), taking our laboratory-validated Condensed PoC (**TRL 4**) across three 4-week Agile sprints to **TRL 5** (mandatory floor) and **TRL 6** (stretch target in a relevant air-gapped customs/on-prem environment) within the £60,000 fixed-price envelope.
