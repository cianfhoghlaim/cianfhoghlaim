# 03 — Air-Gapped AI Pipeline Adaptation & 2026 Open-Source Foundation Models

> **Sources Synthesised (Local Offline Extraction from `stedding/hmgcc/`):**
> 1. `AI%20Pipeline%20Adaptation%20for%20Co-Creation%20Bid.pdf.pdf` (14 pages, 33 references — *Strategic Architecture and Proposal Blueprint: Air-Gapped Multimodal AI Assistants for National Security Vulnerability Research*)
> 2. `Hugging%20Face%20&%20Open%20Source%20Models.pdf.pdf` (14 pages, 37 references — *The 2026 State of Open-Source Foundation Models: Architectural Innovations, Agentic Workflows, and Test-Time Compute*)

---

## 1. Architectural Evolution: From Cloud-First Legacy to Sovereign Air-Gapped Monorepo

`AI Pipeline Adaptation for Co-Creation Bid.pdf` originally formulated the April 2026 transition plan from the legacy `kings_college_galway` repository (`sruth/oideachais`, `sruth/bonneagar`, `sruth/meaisínfhoghlaim`, `Qwen2.5-VL 7B`, `Gemma 3`) into an air-gapped national-security prototype. In our production December 2026 **`cianfhoghlaim` monorepo**, every layer of that blueprint has been upgraded to the 2026 open-source frontier and isolated inside the bounded **`sruth/cianchosaint`** vertical ([AGENTS.md](../../../AGENTS.md)):

| Pipeline Layer | April 2026 Research Blueprint | December 2026 Production `cianfhoghlaim` / `sruth/cianchosaint` Realisation |
|:--|:--|:--|
| **Zone A Pre-Deployment Harvesting** | Firecrawl `/extract` v2 (`Spark 1 Pro`) + Browserbase `Stagehand` semantic caching prior to severing network access | Self-hosted **`Crawl4AI v0.9.6` / `OssBrowserRouter`** primary (Firecrawl optional fallback), strictly gated by `osint_allowlist.yaml` + `dlt+ Cache` offline quarantine before air-gap transfer |
| **Declarative Data & Ontology Ingestion** | `dlt` nested JSON shredding into relational component hierarchies (`dlt+ Cache` + `dlt` MCP tools) | `sruth/cianchosaint/dlt_sources/hardware_forensics/` + `dlt_sources/british_isles/hmgcc/` (`dlt 1.28+` Apache Arrow columnar EL) + **`CocoIndex v1.4`** incremental `google/embeddinggemma-2` (`768-d`) hybrid vector/FTS RRF indexing |
| **Embedded Multimodal Lakehouse** | `DuckLake` (SQLite/DuckDB ACID catalog + snapshot time-travel) + `LanceDB` (`Lance v2.2 Blob V2`) + zero-copy Arrow `lance` DuckDB extension | Embedded **`DuckDB 1.5` + `DuckLake 1.0` + `LanceDB v2.2 (Blob V2)`** for offline workstation persistence (`md:cianchosaint` / MotherDuck strictly restricted to Zone A public OSINT) |
| **Air-Gapped Cognitive & Vision Runtime** | 4-bit Unsloth `Qwen2.5-VL 7B` (`7–8 GB` VRAM) + `Gemma 3` + Unsloth Vision RL (`GRPO`/`GSPO`) + vLLM secondary entailment verifier | **3-Tier Canonical Model Policy:** Zone A R&D uses **Gemini 4 Carbon/Neon/Hydrogen**; **Zone B (`ClearanceScope.INTERNAL` / `RESTRICTED`)** enforces fail-closed zero cloud egress on **local Unsloth Studio `Gemma 4` (`E4B` & `26B-A4B MoE`, Apache-2.0, `:8888`)** + deterministic **Macro-Topological Verifier** fallback |
| **Schema & Hallucination Guardrails** | Secondary lightweight entailment checker + source-citation scoring | **`Pydantic v2 + HF Transformers v0.226.3`** typed contracts (`schemas_src/sruth/cianchosaint/processing/hmgcc_hardware_forensics.py`) + topological residual scoring + ADK 2.16 / AG-UI HITL confirmation gates |
| **Sovereign Packaging & UI** | Air-gapped Docker Compose + local DuckDB WASM browser UI | `bonneagar/stacks/{bailo,gaffer,hmgcc-poc}` (`compose.airgap.yaml`, `internal: true` zero-egress network) + UKIC **`ic-ui-kit`** Marimo workbench & TanStack Start + CopilotKit/AG-UI surface |

---

## 2. 2026 Open-Source Foundation Model Audit (`Hugging Face & Open Source Models.pdf`)

By mid-2026, open-weight foundation models shifted from parameter-count brute force to **test-time compute scaling** (`<think>` deliberation + post-training RL), **sparse Mixture-of-Experts (MoE)** routing, **linear/shared-KV long-context attention**, and **deterministic structured visual/schema generation**.

### 2.1 Head-to-Head Model Matrix for HMGCC On-Premises Deployment

| Model Family (2026) | Architecture & Active Params | Context Window | Licence & Supply-Chain Posture | Key 2026 Benchmarks | HMGCC Deployment Fit (`78b7c162` & Sibling Challenges) |
|:--|:--|:--|:--|:--|:--|
| **Google `Gemma 4 E2B` & `E4B`** | Dense edge multimodal (`2.3B` / `4.5B` effective; `5.1B` / `8B` w/ embeddings) + **Per-Layer Embeddings (PLE)** + **USM Conformer native audio** | `128,000` tokens (512-tok sliding + global dual-RoPE + **Shared KV Cache**) | **Apache-2.0** (unrestricted commercial & gov handover; Western provenance) | `E4B`: `69.4%` MMLU Pro, `58.6%` GPQA Diamond, `52.0%` LiveCodeBench v6; native `1000×1000` JSON bbox detection | **Tier-3 Laptop Default (`4–8 GB` VRAM):** Fits HMGCC's reference `4–8 GB` Windows/Ubuntu laptop comfortably in 4-bit Unsloth GGUF; variable-aspect-ratio vision encoder (`70–1120` tok/image) + native audio (reusable for Wargaming Audio). |
| **Google `Gemma 4 26B-A4B MoE` & `31B Dense`** | Sparse MoE (`26B` total / **`4B` active/tok**) & Dense (`31B`) multimodal VLM + **Shared KV Cache** (`num_kv_shared_layers`) | `256,000` tokens (1024-tok sliding + global dual-RoPE) | **Apache-2.0** (unrestricted commercial & gov handover) | `26B-A4B`: **`88.3%`** AIME 2026, **`77.1%`** LiveCodeBench v6, **`82.3%`** GPQA Diamond (`31B`: `89.2%` AIME, `2150` Codeforces ELO, `85.2%` MMLU Pro) | **Tier-3 On-Prem Workstation / Server Default (`16–24 GB` VRAM):** Near-31B reasoning accuracy at 4B active-parameter latency; native `1000×1000` spatial bounding-box grounding without external grammar wrappers. |
| **Alibaba `Qwen3.6-35B-A3B MoE` & `Qwen3.6-27B Dense`** | Hybrid `16 × (3 × Gated DeltaNet O(N) -> 1 × Gated Attention GQA)` + **Multi-Token Prediction (MTP)** + **Thinking Preservation** | `262,144` native -> **`1,010,000`** via YaRN (`factor=4.0`) | Open weights (permitted by HMGCC Q42/Q81 if documented in Bailo Model Card) | `27B`: **`77.2%`** SWE-bench Verified, **`59.3%`** Terminal-Bench 2.0, **`94.1%`** AIME 2026, **`87.8%`** GPQA, **`82.9%`** MMMU, **`92.5%`** RefCOCO (`35B-A3B`: `73.4%` SWE-bench in `18–24 GB` dynamic quant) | **Optional High-Context On-Prem Server Engine:** Ideal via SGLang (`>=0.5.10`, `--speculative-algo NEXTN`) or vLLM (`>=0.19.0`, `qwen3_next_mtp`) on HMGCC's `>=70B`-capable OpenAI endpoint for 1M-token schematic/codebase synthesis. |
| **Zhipu AI `GLM-5`** | Massive MoE (`744B` total / `40B` active, 256 experts top-8, **DeepSeek Sparse Attention** + **Slime** async RL; trained on Huawei Ascend / MindSpore) | `200,000` (`202,752` verified) | **MIT Licence** (non-NVIDIA supply-chain benchmark) | **`77.8%`** SWE-bench Verified, `73.3%` SWE-bench Multilingual, `92.7%` AIME 2026 I, **#1 OSS on Vending Bench 2 (`$4,432`)** | **Reference Benchmark Only (Not Laptop-Viable):** Requires multi-GPU institutional cluster even in FP8; useful solely as a benchmark comparison point. |
| **Bria AI `FIBO` & `FIBO-Edit`** | `8B` Diffusion Transformer (DiT flow-matching) + `SmolLM3-3B` + `Wan 2.2 VAE` + `DimFusion` over **Visual GenAI Language (VGL)** 1,000-word JSON schemas | Long structured JSON blueprints | **`bria-fibo` Non-Commercial base licence** (100% licensed training data; commercial API needed for commercial redistribution) | Deterministic disentangled single-key JSON image editing without prompt drift | **Zone A R&D Only (`deliverable_to_hmgcc=False`):** Do **not** include FIBO renders in the royalty-free HMGCC dataset handover unless commercially licensed; use BSD-3 `gVirtualXRay` for all handed-over synthetic X-rays. |

### 2.2 Deep-Dive Architectural Mechanics Powering Our Air-Gap Runtime

1. **Gemma 4 Shared KV Cache & Per-Layer Embeddings (PLE):**
   - *Shared KV Cache:* In long-context local inference, VRAM is dominated by KV-cache growth rather than static weights. Gemma 4 configures its terminal `num_kv_shared_layers` decoder blocks to reuse KV projections from the most recent non-shared block of matching attention type (512/1024 sliding vs pruned-RoPE global), slashing decoding VRAM and FLOPS on 4–8 GB laptops.
   - *Per-Layer Embeddings (PLE) on E2B/E4B:* Instead of forcing the initial token embedding to front-load all downstream semantics, PLE synthesises a lightweight per-layer vector (combining discrete token identity + learned context projection) before soft multimodal vision/audio tokens merge, modulating each layer's residual stream late-bound at minimal parameter cost.
   - *Configurable Multimodal Token Budgets:* Gemma 4's variable-aspect-ratio vision encoder preserves true aspect ratio via 2D RoPE (crucial for elongated `~2:1` smartphone X-ray radiographs!) and exposes dynamic per-image budgets of **`70, 140, 280, 560, or 1120` tokens** — letting conveyor triage run at `140–280` tokens/scan (`<100 ms` VLM pass) and secondary deep inspection run at `1120` tokens/scan.
2. **Hugging Face Spring 2026 Platform Primitives (Kernel Hub & Quantization Buckets):**
   - *Embodied & Spatial Dataset Surge:* Robotics/spatial datasets on Hugging Face jumped `23.6×` from `1,145` (2024) to `26,991` (2025, #1 category ahead of text's `~5,000`), directly accelerating spatial bounding-box grounding in open VLMs.
   - *Kernel Hub:* Replaces brittle local CUDA compilations with pre-built kernels (`use_kernels=True`, `attn_implementation="kernels-community/flash-attn2"` or `vllm-flash-attn3`), locked by default to trusted namespaces (`allow_all_kernels=False`) for NCSC supply-chain safety — **vendored offline into our air-gap container image prior to handover**.
   - *Unsloth Dynamic 2.0 & 4-Bit Quantization Buckets:* Selectively preserves higher bit-precision on outlier attention/routing weights while quantizing dense FFNs to 4-bit GGUF, keeping `Gemma 4 E4B` under `~4.5 GB` VRAM and `Gemma 4 26B-A4B` / `Qwen3.6-35B-A3B` inside `16–24 GB` VRAM without degrading spatial reasoning.
3. **Unsloth Vision Reinforcement Learning (`GRPO` / `GSPO`) & `Unsloth Standby`:**
   - Standard supervised fine-tuning (SFT) struggles to enforce calibrated uncertainty and strict visual grounding on rare hardware anomalies. Unsloth's 2026 **Vision RL** (`Group Relative Policy Optimization` / `Group-wise Supervised Policy Optimization`) trains VLMs `2×` faster using **`90%` less VRAM** than standard FlashAttention-2 RL pipelines, while **`Unsloth Standby`** extends effective context windows by `1.7×` with zero extra VRAM penalty.
   - Reward functions explicitly penalise ungrounded component claims and reward exact IoU overlap against `gVirtualXRay` ground-truth anomaly masks plus calibrated low-confidence abstention when a phone is severely occluded.

---

## 3. Canonical Mapping to Cianfhoghlaim's Stack & 12-Week Delivery Plan

### 3.1 End-to-End Two-Stage X-Ray Verification Pipeline (`sruth/cianchosaint/meaisinfhoghlaim/hmgcc_poc/`)

To satisfy both HMGCC's **conveyor-speed customs triage ("Evelyn Rogers")** and **100% deterministic offline operation**, our Condensed PoC pairs classical physics/topology verification with schema-constrained local VLM explanation:

1. **Stage A — Deterministic Physics & Macro-Topological Verifier (`<50 ms` CPU-only, zero GPU dependency):**
   - Multi-scale registration aligns incoming `.HIF` / `.DCS` / `TIFF` / `BMP` / `JPEG` radiographs (including dual-energy `Z_eff` channels) against golden parametric OEM/FCC/Fairphone templates stored in `DuckLake 1.0` + `LanceDB Blob V2`.
   - Computes structural attenuation residuals, connected-component masks, and adjacency-graph diffs (`topological_verifier.py`), flagging all macro counterfeit/implant classes (dummy camera voids, high-Z steel ballast, missing MagSafe rings, shifted/generic battery BMS, side-rail IR LED triads, ultrasonic LC coils, parasitic RF trace taps, BGA/interposer thickness shims) with calibrated confidence scores and visual heatmaps.
2. **Stage B — Schema-Constrained Local Gemma 4 Multimodal Explanation (`airgap_inference.py` + `Pydantic v2 + HF Transformers`):**
   - Enforces `ClearanceScope.INTERNAL` / `RESTRICTED` (any cloud URL raises `ClearanceViolationError` fail-closed).
   - Calls Tier-3 local Unsloth `Gemma 4` (`http://localhost:8888/v1`) through typed Pydantic v2 + HF Transformers contracts (`hmgcc_hardware_forensics.py` -> `XRayInspectionVerdict`, `CovertImplantFinding`, `DatasetProvenanceAttestation`), combining visual heatmap overlays with plain-English customs officer explanations (achieving Desirable Requirement #3: *"explain its classification in pictures, text or both"*), and falls back seamlessly to deterministic structured report synthesis if no GPU endpoint is attached.
3. **Stage C — Zero-Redevelopment New-Model Onboarding (`CocoIndex 1.4` + `dlt`):**
   - Adding a 13th or 50th phone SKU requires **zero code changes**: an operator adds the permissive `.STL` / ECAD dimensional spec (`FCC KDB 726920` / OEM repair manual), triggers `physics_xray_synth.py` (`gVirtualXRay` batch) + `dlt` Arrow load + incremental `CocoIndex 1.4` (`App.update(component_selector=...)`), and exports an updated **Bailo v2 Data Card & Model Card**.

### 3.2 Adapting the £60,000 / 12-Week Delivery Blueprint to *Counterfeit phone finder*

Adapting the `£60,000` budget and Agile sprint structure from `AI Pipeline Adaptation for Co-Creation Bid.pdf` directly to HMGCC's confirmed **`3 × 4-week` sprint preference** (`2df27754` Q29/Q94, fixed firm-price milestone invoicing via Cranfield University, kick-off **19 March 2027**):

| Sprint / Cost Line | Cadence / Allocation | Concrete *Counterfeit phone finder* (`78b7c162`) Milestone & TRL Gate |
|:--|:--|:--|
| **Sprint 1 (Weeks 1–4)** | Fixed Milestone 1 (`£20,000`) | **Dataset & Multi-Format Foundation (TRL 4 -> TRL 5 entry):** Onboard `12` phone models across `>=4` OEMs (Apple, Samsung, Google Pixel, Fairphone + ODM mid-range) via FCC 180-day + OEM specs into `gVirtualXRay` + `COMPASS-XP` + `FICS PCB` (`deliverable_to_hmgcc=True`); wire `.HIF`, `DICOS (.dcs)`, `TIFF`, `BMP`, `JPEG` parsers into `DuckLake` + `LanceDB Blob V2`; ingest initial HMGCC sample scans (arriving W1–W4 per Q38). |
| **Sprint 2 (Weeks 5–8)** | Fixed Milestone 2 (`£20,000`) | **Topological + Gemma 4 Vision RL Classifier (TRL 5 validated):** Train & calibrate Macro-Topological Verifier + Unsloth `Gemma 4` Vision RL (`GRPO`) across genuine vs counterfeit/implant cohorts, exceeding `>80%` independent validation accuracy with calibrated confidence scores, visual heatmaps + plain-text explanations, and one-command new-model retraining. |
| **Sprint 3 (Weeks 9–12)** | Fixed Milestone 3 (`£20,000`) | **On-Premises Air-Gap Packaging & Handover (TRL 5 -> TRL 6 stretch):** Package self-contained Ubuntu / Windows / vSphere + `compose.airgap.yaml` (`ic-ui-kit` customs workstation + Bailo v2 Model/Data Cards + Gaffer topology + Stroom `OFFICIAL` audit logs), execute Milton Keynes SME acceptance trials, and hand over prototype + open royalty-free dataset + final technical report. |
| **Cost Breakdown (inside £60k ex-VAT cap)** | **£60,000 Total** | **Data & Physics Simulation Engineering:** `£22,000` · **AI / Vision RL & Topological Verification:** `£24,000` · **ICDS Workstation UI & On-Prem Air-Gap Packaging:** `£8,000` · **Dedicated Offline GPU Test Workstation / Reference Handsets:** `£4,000` · **Agile PM, Governance & Overheads:** `£2,000` (**£0 recurring cloud/API fees**). |
