# Local Models, Pydantic v2 Schemas & Meaisínfhoghlaim OCR/VLM Handbook

> Unified reference for `cianfhoghlaim`'s **3-tier model routing & MacBook Pro M4 Max (`bunchloch`, 48 GB) local Unsloth Studio Gemma 4 (`:8888`) hardware budget**, **`MODEL_REGISTRY`**, **`schemas_src/` (240 schemas) & canonical BIEP v3 clients**, **standalone PDF corpus & VLM workbench**, and the **Meaisínfhoghlaim v3/v5 OCR/HTR operator surface** (11 sub-packages, 24 OCR/VLM models × 4 backends, 7 document converters, 4-path RAGAS ensemble, storage layout, 4-cadence schedules, and operator FAQ).
>
> Navigation: [docs/README.md](README.md) · [Root README](../README.md) · Companion Handbooks: [ANTIGRAVITY-AND-ECOSYSTEM.md](ANTIGRAVITY-AND-ECOSYSTEM.md) · [CURRICULUM-AND-BIEP.md](CURRICULUM-AND-BIEP.md) · [DATA-LAKEHOUSE-AND-PIPELINES.md](DATA-LAKEHOUSE-AND-PIPELINES.md) · [ONBOARDING-AND-CHEATSHEET.md](ONBOARDING-AND-CHEATSHEET.md) · [OBSERVABILITY.md](OBSERVABILITY.md) · [SECURITY-SECRETS-AND-EDGE.md](SECURITY-SECRETS-AND-EDGE.md) · [stacks/README.md](stacks/README.md)

---

## Table of Contents

1. [Core Runtime Rules & MacBook Pro M4 Max (48 GB) Hardware Budget](#1-core-runtime-rules--macbook-pro-m4-max-48-gb-hardware-budget)
2. [Master Local Model Inventory (`MODEL_REGISTRY` & `VISION_MODELS`)](#2-master-local-model-inventory-model_registry--vision_models)
3. [Local Disk Cache Audit, Tiered Download Plan & 48 GB M4 Max Tuning](#3-local-disk-cache-audit-tiered-download-plan--48-gb-m4-max-tuning)
4. [Pydantic v2 + HF Transformers Schema Architecture (`schemas_src/`) & BIEP v3 Canonical Clients](#4-structured-schema-architecture-schemas_src--biep-v3-canonical-clients)
5. [PDF Corpus Stocktake & Standalone Local VLM Workbench](#5-pdf-corpus-stocktake--standalone-local-vlm-workbench)
6. [Meaisínfhoghlaim v3/v5 OCR/HTR Operator Surface & Quickstart](#6-meaisínfhoghlaim-v3v5-ocrhtr-operator-surface--quickstart)
7. [Meaisínfhoghlaim Architecture: 11 Sub-Packages, 24 OCR/VLM Client & 7 Converters](#7-meaisínfhoghlaim-architecture-11-sub-packages-24-ocrvlm-client--7-converters)
8. [Meaisínfhoghlaim Storage Layout, MotherDuck Dives & 4-Cadence Cron Schedule](#8-meaisínfhoghlaim-storage-layout-motherduck-dives--4-cadence-cron-schedule)
9. [Meaisínfhoghlaim Operator FAQ](#9-meaisínfhoghlaim-operator-faq)

---

## 1. Core Runtime Rules & MacBook Pro M4 Max (48 GB) Hardware Budget

> **Audit baseline:** 2026-12-21 on `bunchloch` — MacBook Pro (`Mac16,5`, `MX313B/A`), Apple M4 Max (16-core CPU: 12P + 4E), 48 GB Unified Memory.  
> **Canonical routing chain:** Tier 1 Google AI Ultra (`Gemini 4 Carbon / Neon / Hydrogen`) → Tier 2 Vertex AI (`gemini-3.5-flash`) → **Tier 3 Local Unsloth Studio Gemma 4 (`:8888/v1` on native macOS Metal GPU)**.
> **Canonical code & skills:** [`../packages/model-registry/`](../packages/model-registry/) (`MODEL_REGISTRY`, `offline_registry.py`) · [`../scripts/verify-unsloth-serve.sh`](../scripts/verify-unsloth-serve.sh) · [`../scripts/pdf_corpus_stocktake.py`](../scripts/pdf_corpus_stocktake.py) · [`../.agents/skills/unsloth/SKILL.md`](../.agents/skills/unsloth/SKILL.md) · [`../.agents/skills/centralized-registry/SKILL.md`](../.agents/skills/centralized-registry/SKILL.md).

### 1.1 Three Non-Negotiable Runtime Rules

1. **Zero-Egress `stedding/` Boundary:** Any workload touching `stedding/` (private vaults `identity/`, `dlithe_vault/`, `chosaint_vault/`, local GGUFs, DuckLake caches) **must** route exclusively to Tier-3 local Unsloth Studio Gemma 4 (`http://localhost:8888/v1` on host; `http://host.docker.internal:8888/v1` from containers), enforced automatically by `offline_registry.is_offline_mode(source_path)` or `CIANFHOGHLAIM_OFFLINE_ONLY=1`.
2. **No Metal Inside Docker Desktop:** Docker Desktop on macOS runs inside a Linux VM without Metal GPU passthrough (`bonneagar/stacks/llama-swap/compose.yaml`, `bonneagar/stacks/unsloth-serve/compose.yaml`). Always run Unsloth Studio natively on macOS (`unsloth studio -p 8888`).
3. **Embedder Dtype Guard:** Load `google/embeddinggemma-2` (768-d MRL) in `bfloat16` (MPS/CUDA) or `float32` (CPU) — **never `float16`** (which overflows to `NaN`).

### 1.2 Live Hardware & Disk Snapshot (`bunchloch`, Verified 2026-12-21)

| Metric | Verified Value | Operational Meaning |
| :--- | :--- | :--- |
| **Model** | MacBook Pro (`Mac16,5`, `MX313B/A`) | Apple Silicon M4 Max |
| **CPU** | 16 cores (12 Performance, 4 Efficiency) | Strong fallback for tokenization, DuckDB, and light CPU OCR |
| **Unified Memory** | **48 GB** (`51,539,607,552` bytes) | Shared between CPU, macOS, Docker VM, and Metal GPU |
| **Safe Metal GPU Budget** | **~36 GB** (recommended cap) | Reserves ~12 GB for macOS, IDE, Docker Desktop, DuckDB/LanceDB |
| **Internal APFS Disk (`/System/Volumes/Data`)** | **926 GiB total / 890 GiB used / 11 GiB free (99% full)** | **CRITICAL BLOCKER:** Free ≥25–40 GB or mount an external APFS NVMe SSD before downloading `gemma-4-26B-A4B` (~14–16 GB) |
| **Mounted Volumes (`/Volumes/`)** | `Macintosh HD`, `.timemachine`, `Disk Inventory X 1.3` | No external SSD mounted at audit time |

### 1.3 External SSD Strategy & Container URL Wiring

```bash
# Recommended external APFS NVMe SSD layout (e.g., /Volumes/ModelsSSD)
export HF_HOME="/Volumes/ModelsSSD/huggingface"
export LLAMA_SWAP_CACHE_DIR="/Volumes/ModelsSSD/gguf"
export TORCH_HOME="/Volumes/ModelsSSD/torch"
```
*(If reclaiming internal space first, inspect `~/.cache/huggingface/hub/models--BAAI--bge-m3` [4.3 GB], `stedding/downloads` [14 GB], `stedding/comics` [6.3 GB], and `stedding/backups` [4.1 GB] before deleting anything.)*

| Execution Environment | `UNSLOTH_BASE_URL` / Endpoint | Notes |
| :--- | :--- | :--- |
| **macOS Host** (`uv run`, Dagster dev, Pydantic v2 + HF Transformers CLI) | `http://localhost:8888/v1` | `offline_registry.py` auto-rewrites `host.docker.internal` → `localhost` outside Docker |
| **Docker Containers** (`litellm`, `dagster`, `hermes`, `openclaw`, `marimo`) | `http://host.docker.internal:8888/v1` | Bridges from Docker Linux VM to native macOS Unsloth Studio Metal server |
| **Native `llama-swap` (host)** | `http://localhost:8080/v1` | Set `LLAMA_NGL=99` for full Metal offload |
| **Docker `llama-swap` (fallback)** | `http://localhost:8080/v1` | Must use `LLAMA_NGL=0` (no Metal passthrough in Linux VM) |

---

## 2. Master Local Model Inventory (`MODEL_REGISTRY` & `VISION_MODELS`)

Grounded in `packages/model-registry/src/cianfhoghlaim/model_registry/__init__.py`, `meaisinfhoghlaim/models/model_registry.py` (`MODEL_REGISTRY`, 7 families), `meaisinfhoghlaim/models/registry.py` (`VISION_MODELS`, `TEXT_MODELS`, `CLASSICAL_OCR`), and `packages/model-registry/src/cianfhoghlaim/model_registry/offline_registry.py`.

> **Why MoE `gemma-4-26B-A4B` is fast on M4 Max:** All ~26.5B parameters (~14–16 GB at `UD-Q4_K_XL` / `Q4_K_M`) sit in unified memory, while only **~4B parameters activate per token** — combining 26B capacity with ~4B dense generation speed.

### 2.1 Primary LLM / MoE & Reasoning (`text_llm`)

| Registry Key / Alias | Exact HF / GGUF Model ID & Quant | Approx Download (GB) | Running RAM / Metal VRAM (weights + KV) | Co-Run on 48 GB? | Exact Project Wiring |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gemma-4-26b-a4b` / `UnslothGemma4` | `unsloth/gemma-4-26B-A4B-it-GGUF` (`UD-Q4_K_XL` / `Q4_K_M` + `mmproj-F16`) | ~14–16 GB (est.) | **8k:** ~18–20 GB · **32k:** ~20–23 GB · **128k:** ~25–30 GB (`q8_0` KV) | **Solo heavy model** (ok with `embeddinggemma-2` + LiteLLM; **never** with Flux/DiffusionGemma or QLoRA) | `MODEL_REGISTRY["gemma-4-26b-a4b"]`, `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` (`UnslothGemma4`, `OfflineLocalTextDirect`), `schemas_src/clients/local_unsloth.py` (`LlamaSwapClient`, `LlamaSwapReasoningClient`), `offline_registry.py`, `bonneagar/stacks/unsloth-serve/compose.yaml`, `meaisinfhoghlaim/models/llama_swap_config.yaml` |
| `gemma-4-12b` / `LlamaSwapExtractionClient` | `unsloth/gemma-4-12B-it-GGUF` (`Q4_K_M` / `UD-Q4_K_XL` + `mmproj-F16`) | ~7–8 GB (est.) | **8k:** ~9–10 GB · **32k:** ~11–13 GB · **128k:** ~16–19 GB | **Yes**, with embedder + Docling (`8G` limit) | `MODEL_REGISTRY["gemma-4-12b"]`, `meaisinfhoghlaim/models/registry.py` (`gemma-4-12B`), `schemas_src/clients/local_unsloth.py` |
| `gemma-4-e4b` / `UnslothGemma4Light` | `unsloth/gemma-4-E4B-it-GGUF` (`UD-Q4_K_XL` / `Q4_K_M` + `mmproj-F16`) | ~5 GB (est.) *(395 MB partial on disk)* | **8k:** ~6–7 GB · **32k:** ~8–9 GB · **128k:** ~11–13 GB | **Yes**, easily with embedder + Docling + Docker | `MODEL_REGISTRY["gemma-4-e4b"]`, `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` (`UnslothGemma4Light`, `OfflineLocalVisionDirect`), `offline_registry.py` (default offline vision model) |
| `gemma-4-e2b` | `unsloth/gemma-4-E2B-it-GGUF` / `mlx-community/gemma-4-e2b-it-4bit` | ~3 GB (est.) | **8k:** ~4 GB · **32k:** ~5–6 GB · **128k:** ~7–8 GB | **Yes**, edge/always-on | `MODEL_REGISTRY["gemma-4-e2b"]`, `meaisinfhoghlaim/models/registry.py` (`select_ocr_backend` for PDFs `<5 MB`) |
| `uccix-mistral-24b` | `ReliableAI/UCCIX-Mistral-24B` (transformers) | ~48 GB fp16 / ~14–16 GB 4-bit (est.) | 4-bit: ~18–22 GB (8k–32k) *(fp16 won't fit)* | Only quantized 4-bit & solo | `MODEL_REGISTRY["uccix-mistral-24b"]`, `meaisinfhoghlaim/models/registry.py` (`languages=["ga"]`) |
| `uccix-llama-3.1-8b` | `ReliableAI/UCCIX-Llama-3.1-8B` (transformers) | ~16 GB fp16 / ~5 GB 4-bit (est.) | 4-bit: ~7–9 GB (8k–32k) | **Yes** (at 4-bit) | `MODEL_REGISTRY["uccix-llama-3.1-8b"]`, `meaisinfhoghlaim/models/registry.py` (`languages=["ga"]`) |
| `gemma-3-27b-it` / `gemma-2-9b` | `unsloth/gemma-3-27B-it-GGUF` / `unsloth/gemma-2-9b` | ~16–17 GB / ~5.5 GB (est.) | Dev-profile benchmark baselines | Swap via Studio | `MODEL_REGISTRY` (`profile="dev"` only) |
| `qwen3.6-35b-a3b` *(inactive)* | `Qwen/Qwen3.6-35B-A3B` (`vllm_sglang`, `available=False`) | ~18–24 GB (est.) | ~18–24 GB+ VRAM | **No** — do not co-run with `26B-A4B` | `MODEL_REGISTRY["qwen3.6-35b-a3b"]` (opt-in Zone B only; disabled) |

> **Tombstoned keys (do not download — auto-redirected in `MODEL_REGISTRY._LEGACY_ROLE_REDIRECTS`):** `qwen3.8-27b`, `qwen3.8-2.4t-a95b`, `deepseek-v4-pro`, `deepseek-v4-flash`, `kimi-k2.7-code`, `kimi-k3`, `nemotron-3.5-lightning-30b-a3b`, `muse-glimmer-30b`, `minimax-m2.5`, `magistral-small-2509`, `qwen3.6-27b-mtp`, `qwen3.7-plus`, `qwen3-coder-next`, `uccix-llama2-13b`, `minimax-m3`, `kimi-k2.6`, `glm-5.1`.

### 2.2 Multimodal Vision / OCR / HTR (`ocr_vision`)

| Registry Key / Alias | Exact HF / GGUF Model ID & Quant | Approx Download (GB) | Running RAM / Metal VRAM | Co-Run on 48 GB? | Exact Project Wiring |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gemma-4-26b-a4b-vision` / `comic-scholarship-vlm` / `xmen-scene-vlm` / `syllabus-diagram-vlm` | `unsloth/gemma-4-26B-A4B-it-GGUF` + `mmproj-F16.gguf` | Shared with `gemma-4-26b-a4b` (+ ~0.8–1.2 GB `mmproj`) | **8k–32k:** ~20–24 GB (with vision encoder) | Solo heavy model (shares text weights) | `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` (`UnslothGemma4Vision`, `LocalVisionGemma4`), `leaving_cert_source.py` (`GAEILGE_MODEL_KEY`), `_htr_ensemble.py`, `lcga_exam_papers.py`, `dlt_sources/media_comics/comics/*/source.yaml`, `tg4_player_shows.py` |
| `hades-boon-vlm` / `media-descriptor-vlm` / `sol-particle-companion-vlm` / `gemma-4-e4b-vision` | `unsloth/gemma-4-E4B-it-GGUF` + `mmproj-F16.gguf` | Shared with `gemma-4-e4b` (+ ~0.6–0.9 GB `mmproj`) | **8k–32k:** ~7–10 GB | **Yes** | `MODEL_REGISTRY` (`ocr_vision`), `offline_registry.py` (`OFFLINE_VISION_CLIENTS`), `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` (`HadesBoonClient`, `ComicParticleClient`, `GbaMagicClient`) |
| `gemma-4-12b-vision` | `unsloth/gemma-4-12B-it-GGUF` + `mmproj-F16.gguf` | Shared with `gemma-4-12b` (~7–8 GB est.) | **8k–32k:** ~11–14 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `llama_swap_config.yaml`, `dlt_sources/media_comics/comics/*/source.yaml` (`vlm_secondary`) |
| `granite-docling-258M` | `ibm-granite/granite-docling-258M-mlx` | ~0.5–1.0 GB (est.) | ~1–2 GB | **Yes** (always-on) | `meaisinfhoghlaim/models/registry.py`, `bonneagar/stacks/mlx-omni/` (`:10240`) |
| `paddleocr-vl-1.6` | `PaddlePaddle/PaddleOCR-VL-1.6-GGUF` (958.6M) | ~0.7–1.2 GB (est.) | ~2–3 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `llama_swap_config.yaml` (`:8091`) |
| `dots-ocr` | `mlx-community/dots.ocr-4bit` (3.0B) | ~2 GB (est.) | ~3–5 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `bonneagar/stacks/dots-ocr/` (`:8001`) |
| `molmo2-4b` / `molmo2-8b` | `allenai/Molmo2-4B` / `allenai/Molmo2-8B` | ~10 GB / ~17 GB fp16 (est.) | `molmo2-8b`: ~10–12 GB (4-bit) / ~18 GB (fp16) | `molmo2-8b` swap with `26B-A4B` | `meaisinfhoghlaim/models/registry.py` (`select_ocr_backend` for marking schemes & high image density) |
| `olmocr-2-7b-1025` | `allenai/olmOCR-2-7B-1025` (8.3B, Qwen2.5-VL base) | ~16 GB fp16 (est.) | ~18 GB (bf16) / ~6–8 GB (4-bit) | Swap with `26B-A4B` | `meaisinfhoghlaim/models/registry.py`, `bonneagar/stacks/olmocr/` |
| `internvl3-8b` | `unsloth/InternVL3-8B-GGUF` (8.5B) | ~5–6 GB `Q4_K_M` (est.) | ~7–9 GB | **Yes** | `meaisinfhoghlaim/models/registry.py` |
| `gemma-3-4b` *(legacy)* | `unsloth/gemma-3-4b-it-GGUF` | ~2.5–3.5 GB (est.) | ~4–5 GB | **Yes** | `meaisinfhoghlaim/models/registry.py` (prefer `gemma-4-E4B`) |

### 2.3 Classical OCR & Layout Docker Stacks (`CLASSICAL_OCR`)

| Stack Key | Image / Service & Port | Approx Size | Running RAM Limit | Co-Run on 48 GB? | Exact Project Wiring |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `docling-serve` | `ghcr.io/ds4sd/docling-serve:v0.4.0` (`:5001` in `compose.yaml`) | ~3–5 GB image | Capped at **`8G`**, 4 CPUs | **Yes** (if `26B-A4B` ≤32k ctx) | `bonneagar/stacks/docling-serve/compose.yaml`, `schemas_src/clients/ocr_ensemble.py` (`Docling`), `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` (`DoclingEnsembleClient`) |
| `unstract` | `docker.io/unstract/api:latest` (`:8002` in `CLASSICAL_OCR`, `:8000` in `ocr_ensemble.py`) | ~2–4 GB | ~2–4 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `schemas_src/clients/ocr_ensemble.py` (`Unstract`), `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` (`UnstractEnsembleClient`) |
| `paddleocr` | `docker.io/paddlepaddle/paddleocr:latest` (`:8891`) | ~2–3 GB | ~2–3 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `bonneagar/stacks/paddleocr/` |
| `tesseract` / `tesseract-shadow` | `docker.io/tesseractshadow/tesseract4re:latest` (`:8889` / `:8890`) | ~0.5–1 GB each | ~0.5–1 GB | **Yes** | `meaisinfhoghlaim/models/registry.py` *(ports `:8889`/`:8890` overlap with `unsloth-serve` `:8889` & `image_gen` `:8890` if run simultaneously)* |
| `dots-ocr` (stack) | `docker.io/rednote-hilab/dots.ocr-serve:latest` (`:8001`) | ~3–6 GB | ~4–6 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `bonneagar/stacks/dots-ocr/` |

### 2.4 Embeddings, Rerankers, Speech/TTS/ASR & Image Generation

| Family | Registry Key / Alias | Exact HF / GGUF Model ID | Approx Size | Running RAM | Co-Run on 48 GB? | Exact Project Wiring |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`embedder`** *(canonical)* | `google/embeddinggemma-2` | `google/embeddinggemma-2` (768-d MRL: 768/512/256/128, 8K ctx, `bfloat16`/`float32`) | ~1.5–2.5 GB | ~1.5–3 GB | **Yes**, always-on | `MODEL_REGISTRY`, `cocoindex_flows/_shared/{_lifespan,embedder}.py`, `dlt_sources/destinations/lancedb.py` |
| **`embedder`** | `embeddinggemma-300m` | `unsloth/EmbeddingGemma-300M` (`google/embeddinggemma-300m`) | ~0.6–1.2 GB | ~1–1.5 GB | **Yes** | `MODEL_REGISTRY["embeddinggemma-300m"]` |
| **`embedder`** *(legacy fallback)* | `BAAI/bge-m3` | `BAAI/bge-m3` (1024-d multilingual) | **4.3 GB (verified)** | ~2.5–3.5 GB | **Yes** | `MODEL_REGISTRY["BAAI/bge-m3"]`, `cocoindex_flows/_shared/embedder.py` |
| **`embedder`** | `BAAI/bge-large-en-v1.5` / `all-MiniLM-L6-v2` | `BAAI/bge-large-en-v1.5` (1024-d) / `sentence-transformers/all-MiniLM-L6-v2` (384-d) | ~1.3 GB / ~0.09 GB | ~1.5–2 GB / ~0.3 GB | **Yes** | `MODEL_REGISTRY` |
| **`rerank`** | `BAAI/bge-reranker-v2-m3` / `jina-reranker-v2-base-multilingual` | `BAAI/bge-reranker-v2-m3` (local `CrossEncoder`) / `jinaai/jina-reranker-v2-base-multilingual` (API default) | ~2.2 GB / 0 GB | ~2.5–3 GB / 0 GB | **Yes** | `MODEL_REGISTRY`, `cocoindex_flows/_shared/reranker.py` (`RERANK_PROVIDER=local`) |
| **`voice` (TTS)** | `chatterbox` | `ResembleAI/chatterbox` | ~2–4 GB | ~3–5 GB | **Yes** (not with Flux) | `MODEL_REGISTRY["chatterbox"]`, `agents/api/_cianfhoghlaim_api/services/{chatterbox,tts_router}.py` |
| **`voice` (TTS)** | `facebook/mms-tts-{gle,cym,gla}` | `facebook/mms-tts-{gle,cym,gla}` (`VitsModel`, `ga`/`cy`/`gd`) | ~0.15 GB each | ~0.5 GB each | **Yes** | `tts_router.py` (Connacht/Munster/Ulster/ga/cy/gd) |
| **`voice` (TTS)** | `orpheus-tts-3b` / `sesame-csm-1b` / `aba-tts` | `unsloth/orpheus-3b-0.1-ft-unsloth-bnb-4bit` / `unsloth/Sesame-CSM-1B` / `cianchek/aba-tts` | ~2–3 GB / ~2 GB / ~1 GB | ~3–5 GB / ~3 GB / ~1.5 GB | **Yes** | `MODEL_REGISTRY` |
| **`voice` (ASR)** | `whisper-large` / `wav2vec2-irish` | `openai/whisper-large-v3` / `cianchek/wav2vec2-large-xlsr-irish` (`ga`) | ~3.1 GB / ~1.2 GB | ~4–6 GB / ~1.5–2 GB | **Yes** (tight with `26B-A4B` + Docker) | `MODEL_REGISTRY` (`asr`, `asr_irish`) |
| **`image_gen` (`:8890`)** | `local/image/svg-diagram-bilingual` | `cianfhoghlaim/svg-diagram-bilingual` (deterministic renderer) | <0.1 GB | Negligible | **Yes** | `MODEL_REGISTRY`, `schemas_src/clients/image_gen.py` (`ImageGenBilingual`) |
| **`image_gen` (`:8890`)** | `local/image/flux2-dev` / `diffusiongemma-26b-a4b` | `black-forest-labs/FLUX.2-dev` / `unsloth/diffusiongemma-26B-A4B-it-GGUF` | ~20–30 GB+ / ~14–18 GB | **~18–28 GB+ / ~18–24 GB+** | **No** — swap with `26B-A4B` | `MODEL_REGISTRY`, `schemas_src/clients/image_gen.py` (`ImageGenDefault`, `InvokeAILocalImageGen`) |
| **`image_gen` (`:8890`)** | `local/image/z-image-turbo` / `sdxl` / `fibo` | `stabilityai/z-image-turbo` / `stabilityai/stable-diffusion-xl-base-1.0` / `fibonet/fibo` | ~6–12 GB / ~6.5 GB / ~4–8 GB | ~8–14 GB / ~8–12 GB / ~6–10 GB | **No** / Tight with `26B-A4B` | `MODEL_REGISTRY`, `schemas_src/clients/image_gen.py` (`ImageGenFast`, `ImageGenLegacy`, `ImageGenDiagrams`) |
| **`training` (QLoRA)** | `--lightweight` / Primary HTR QLoRA | `unsloth/gemma-4-E4B-it-unsloth-bnb-4bit` / `unsloth/gemma-4-26B-A4B-it-unsloth-bnb-4bit` (prefer `UnslothConfig.for_mlx_local()` on Apple Silicon or `for_modal_cloud()` on Modal H100) | ~5–6 GB / ~15–18 GB | ~10–16 GB / ~24–34 GB | **Solo** (stop Studio inference) | `scripts/train_irish_htr_gemma4.py`, `meaisinfhoghlaim/training/local/unsloth_config.py` |

---

## 3. Local Disk Cache Audit, Tiered Download Plan & 48 GB M4 Max Tuning

### 3.1 Verified On-Disk Cache Snapshot (2026-12-21)

- **Complete on disk (`~/.cache/huggingface/hub/` & `~/.unsloth/`):** `models--BAAI--bge-m3` (**4.3 GB**), shared `blobs` (**1.4 GB**), `models--BAAI--bge-small-en-v1.5` (**128 MB**), `models--Snowflake--snowflake-arctic-embed-xs` (**87 MB**), `~/.unsloth/` runtime (`studio/` 3.1 GB + `node/` 199 MB + `llama.cpp/` 166 MB + `audio.cpp/` 66 MB + `whisper.cpp/` 1.3 MB = **3.5 GB**, no GGUF weights).
- **Incomplete / missing:** `models--unsloth--gemma-4-E4B-it-GGUF` (**395 MB** interrupted `.downloadInProgress` blobs from Dec 18; `snapshots/` missing), `models--google--embeddinggemma-2` (**72 KB** metadata only), `models--unsloth--Qwen3.8-27B-GGUF` (**4 KB** tombstoned stub — safe to delete), `stedding/models/gguf/` & `stedding/huggingface/` (**0 B**).

### 3.2 Three-Tier Download Plan (After Freeing ≥25 GB or Mounting External SSD)

```bash
# --- Tier 1: Essential Daily Zero-Egress Stack (~20-22 GB) ---
export LLAMA_SWAP_CACHE_DIR="/Volumes/ModelsSSD/gguf"   # or stedding/huggingface/gguf if internal disk freed
export HF_HUB_DOWNLOAD_TIMEOUT=600

uv run python scripts/download_unsloth_models.py --dry-run
uv run python scripts/download_unsloth_models.py --key gemma-4-26B-A4B --cache-dir "$LLAMA_SWAP_CACHE_DIR"
uv run python scripts/download_unsloth_models.py --key gemma-4-E4B --cache-dir "$LLAMA_SWAP_CACHE_DIR"
hf download google/embeddinggemma-2

# Launch native Metal server on :8888 & run 7-step verification
unsloth studio -p 8888
UNSLOTH_API_KEY="sk-unsloth-local" LITELLM_MASTER_KEY="$LITELLM_MASTER_KEY" \
  bash scripts/verify-unsloth-serve.sh

# --- Tier 2: Full Local OCR + RAG + Celtic TTS Stack (+15-20 GB) ---
hf download ibm-granite/granite-docling-258M-mlx
hf download PaddlePaddle/PaddleOCR-VL-1.6-GGUF
hf download mlx-community/dots.ocr-4bit
hf download BAAI/bge-reranker-v2-m3
hf download facebook/mms-tts-gle facebook/mms-tts-cym facebook/mms-tts-gla
# Optional ASR: openai/whisper-large-v3 (~3.1 GB) + cianchek/wav2vec2-large-xlsr-irish (~1.2 GB)
# Optional Docker: docling-serve:v0.4.0 (~4 GB image, 8G RAM cap)

# --- Tier 3: Specialist / External-SSD Stack (+30-60 GB, external SSD mandatory) ---
# allenai/Molmo2-8B (~17 GB), allenai/olmOCR-2-7B-1025 (~16 GB),
# unsloth/diffusiongemma-26B-A4B-it-GGUF (~14-18 GB), black-forest-labs/FLUX.2-dev (~20-30 GB+),
# ReliableAI/UCCIX-Llama-3.1-8B (~16 GB fp16), QLoRA HTR bases (burst heavy 26B QLoRA to Modal via for_modal_cloud())
```

Switch Pydantic v2 + HF Transformers primary model on demand:
```bash
mise run schema:switch-primary gemma-4-26b-a4b            # 100% local Unsloth Studio
mise run schema:switch-primary gemini-3.5-flash-aistudio  # back to Tier-1 Gemini 4 Neon
```

### 3.3 Practical Tuning, Pitfalls & Alignment Checklist for 48 GB M4 Max

1. **Quantize KV cache at 32k–128k contexts:** Use **`q8_0`** (or `q4_0`) KV cache quantization or cap `-c 32768` (`meaisinfhoghlaim/models/llama_swap_config.yaml`) so `gemma-4-26B-A4B` stays inside the ~36 GB safe Metal budget.
2. **Never co-run `gemma-4-26B-A4B` + Flux/DiffusionGemma + Docker:** Rely on Unsloth Studio auto-unload or `llama-swap` single-model swapping between pipeline stages.
3. **Unify `HF_HOME` and `LLAMA_SWAP_CACHE_DIR`:** Avoid duplicate 15 GB GGUF downloads split across `stedding/huggingface/gguf/` and `~/.cache/huggingface/hub/`.
4. **Enforce `CIANFHOGHLAIM_STRICT_EMBEDDER=1` in production CocoIndex runs:** Prevents silent fallback from `google/embeddinggemma-2` (768-d) to cached `BAAI/bge-m3` (1024-d) or deterministic hash vectors.
5. **Known config alignments to watch before backfills:**
   - `meaisinfhoghlaim/models/registry.py` (`gemma-4-12b-it-GGUF`) vs `model_registry.py` (`gemma-4-12B-it-GGUF`) casing.
   - `scripts/verify-unsloth-serve.sh` (`UNSLOTH_API_KEY=sk-unsloth-local`) vs `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` / `offline_registry.py` (`local-unsloth`).
   - `bonneagar/stacks/docling-serve/compose.yaml` binds `:5001` (not `8100`).
   - `CLASSICAL_OCR` `tesseract` (`:8889`) / `tesseract-shadow` (`:8890`) collide with `unsloth-serve` (`:8889`) and `image_gen` (`:8890`) if started concurrently.

---

## 4. Pydantic v2 + HF Transformers Schema Architecture (`schemas_src/`) & BIEP v3 Canonical Clients

Operational guide complementing [`../schemas_src/README.md`](../schemas_src/README.md) and [`../schemas_src/README.md`](../schemas_src/README.md) (`structured-output-py>=0.226.3`, **240** `schemas_src/*.py` files across `_shared/`, `british_isles/`, `ciancheiltis/`, `clients/`, `processing/`, `sruth/`, `tuatha/`, generating Python Pydantic v2 in `schemas_src/` and TypeScript + Zod in `@cianfhoghlaim/contracts/`). Related skills: [`../.agents/skills/structured-output/SKILL.md`](../.agents/skills/structured-output/SKILL.md) · [`../.agents/skills/structured-schema-sync/SKILL.md`](../.agents/skills/structured-schema-sync/SKILL.md).

```bash
mise run schema:generate            # Regenerate Python (schemas_src/) + TS (@cianfhoghlaim/contracts/) clients
mise run schemas_src.cli check           # Lint Pydantic v2 schemas (`schemas_src/`)
mise run lint:structured-output-fallbacks      # Verify 3-tier fallback routing
uv run python -m schemas_src.cli status
cd schemas_src && uv run schemas_src.cli test
```

### 4.1 Canonical BIEP v3 Pydantic v2 + HF Transformers Clients (`clients.py` & `_shared/clients.py`)

Introduced in `2026-08-07-biep-v3-hardening-v1` to replace fragmented legacy clients (`ExtractEn`, `ExtractEnStrong`, `LlamaSwapClient`, `LocalVision`), dynamically backed by `MODEL_REGISTRY` via [`../packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py`](../packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py) and [`../schemas_src/_shared/clients.py`](../schemas_src/_shared/clients.py) (re-exported via backwards-compatible shim [`../packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py`](../packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py)):

| Client | Role | Tier 1 (Primary) | Tier 2 (Vertex) | Tier 3 (Local `:8888`) | Typical Use & Budget |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`BIEPV3Extract`** | `default` | `gemini-4-neon-aistudio` | `gemini-3.5-flash` | `gemma-4-26b-a4b` | Single-shot extraction, registry queries, primary curriculum (retries: 3, timeout: 60s, max tokens: 2,048) |
| **`BIEPV3ExtractStrong`** | `strong` | `gemini-4-carbon-aistudio` | `gemini-3.5-flash` | `gemma-4-26b-a4b` | Multi-shot syllabus extraction, marking schemes, complex reasoning (retries: 3, timeout: 120s, max tokens: 4,096) |
| **`BIEPV3ExtractFast`** | `fast` | `gemini-4-hydrogen-aistudio` | `gemini-3.5-flash` | `gemma-4-26b-a4b` | High-fan-out classification and lightweight metadata sweeps |
| **`BIEPV3Vision`** | OCR/VLM | `local/ocr/gemma-4-26B-A4B-vision` (LiteLLM `:4000` / `comic-scholarship-vlm`) | — | Gemma 4 26B-A4B vision (`:8888`) | 4-path OCR/VLM ensemble (Docling + Unstract + vision VLM) |

```python
# Canonical Pydantic v2 StructuredModel + @structured_extractor (schemas_src/)
from cianfhoghlaim.structured_output import StructuredModel, structured_extractor

# // Canonical migration pattern (ExtractEn -> BIEPV3Extract)
# function ExtractCurriculumSyllabus(pdf_text: string, subject: string?) -> SyllabusDocument {
#   client BIEPV3Extract
#   ...
# }
```

### 4.2 Invoking the Per-Jurisdiction `Extract*` Functions from Python

Alongside `ExtractCurriculumSyllabus` (Ireland LC) and `ExtractUKQualSpec` (England AQA/OCR/Edexcel), BIEP v3 (`2026-08-13-biep-v3-systematic-download-ireland-england-v1`, see [`CURRICULUM-AND-BIEP.md`](CURRICULUM-AND-BIEP.md)) defines 6 per-jurisdiction Pydantic v2 + HF Transformers functions routed via `BIEPV3Extract` (each paired with a mandatory `Test {function_name} { ... }` block):

| Function | Jurisdiction | Pydantic v2 + HF Transformers Source File | Return Type |
| :--- | :--- | :--- | :--- |
| `ExtractScotlandSyllabus` | Scotland | `schemas_src/british_isles/scotland/education/subject_taxonomy.py` | `ScotlandSyllabusSpec` |
| `ExtractWalesSyllabus` | Wales | `schemas_src/british_isles/wales/education/subject_taxonomy.py` | `WalesSyllabusSpec` |
| `ExtractNIExamPaper` | Northern Ireland | `schemas_src/british_isles/northern_ireland/education/subject_taxonomy.py` | `NorthernIrelandExamPaper` |
| `ExtractJerseySyllabus` | Jersey | `schemas_src/british_isles/jersey/education/subject_taxonomy.py` | `JerseySyllabusSpec` |
| `ExtractGuernseySyllabus` | Guernsey | `schemas_src/british_isles/guernsey/education/subject_taxonomy.py` | `GuernseySyllabusSpec` |
| `ExtractIsleOfManSyllabus` | Isle of Man | `schemas_src/british_isles/isle_of_man/education/subject_taxonomy.py` | `IsleOfManSyllabusSpec` |

```python
from schemas_src import b
from schemas_src.types import ScotlandSyllabusSpec
from meaisinfhoghlaim.ocr.ensemble.ensembled_extractor import EnsembledExtractor, EnsembleResult

# 1. Direct Python invocation (with heuristic fallback on ValidationError)
try:
    spec: ScotlandSyllabusSpec = b.ExtractScotlandSyllabus(
        pdf_text=pdf_text,
        subject="MATHEMATICS",
        level="HIGHER",
    )
except Exception as exc:
    spec = heuristic_extract_scotland_syllabus(pdf_text)
    log_warning(f"LLM extraction failed: {exc}; using heuristic fallback")

# 2. 4-path OCR ensemble + RAGAS voting (ragas_score >= 0.70 required for asset check)
extractor = EnsembledExtractor()
ens: EnsembleResult = extractor.extract(
    pdf_path="s3://garage/cianfhoghlaim/scotland/higher/mathematics/2024/a1b2c3d4.pdf",
    structured_function="b.ExtractScotlandSyllabus",
    jurisdiction="scotland",
    scope="education",
    subject="mathematics",
    board="sqa",                  # or "na" for non-board jurisdictions
    qualification_level="higher", # or "untiered"
    language="en",
)
# Inspect ens.structured_canonical_row, ens.unstract_json_row, ens.qwen3_vl_row,
# ens.gemma4_row, ens.voted_canonical_row, and ens.ragas_score (0.0-1.0)
```

---

## 5. PDF Corpus Stocktake & Standalone Local VLM Workbench

100% read-only terminal workflow (`read_only=True`, `followlinks=False` — never moves, mutates, or double-counts symlinked PDFs created by `scripts/organize_ireland_pdf_corpus.py --apply`) for auditing and comparing PDF extraction across the 8 British Isles jurisdictions (`ie`, `ni`, `eng`, `sct`, `wls`, `im`, `je`, `gg`).

### 5.1 One-Command Corpus Stocktake CLI

```bash
# Full Republic of Ireland report (Markdown / table / JSON)
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --format markdown
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --subject chemistry --format table
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --check-missing --format table
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --format json --output /tmp/ie_stocktake.json

# Optional PyMuPDF page-1 header peek for opaque examinations.ie filenames (e.g. misc-doc_EN-EX-12345.pdf)
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ie --peek-headers --check-missing --format table

# Lateralize across Northern Ireland & England
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction ni --format table
uv run python scripts/pdf_corpus_stocktake.py --jurisdiction eng --format table

# Lint & dry-run non-destructive symlink organizer
uv run ruff check scripts/pdf_corpus_stocktake.py notebooks/_shared/pdf_observability.py
uv run python scripts/organize_ireland_pdf_corpus.py --dry-run
```

### 5.2 On-Disk Raw PDF Map, Manifests & 4-Layer Processing Status (Verified 2026-12-21)

| Jurisdiction / Storage Surface | Exact Path | Verified Count / Tables |
| :--- | :--- | :--- |
| **Republic of Ireland (`ie`) Raw PDFs** | `../stedding/downloads/british_isles/republic_of_ireland/` | **5,003** regular PDFs (**6,119.2 MB**, SHA-256 tracked) across `curriculumonline.ie/`, `examinations.ie/`, `ncca.ie/`, `oide.ie/`, `pdf_corpus/`, `leaving_certificate/`, `junior_cycle/`, `senior_cycle/`, `aistear/`, `primary/` |
| **Northern Ireland (`ni`) Raw PDFs** | `../stedding/downloads/british_isles/northern_ireland/` | **56** PDFs (**37.7 MB**) across `a_level/`, `gcse/`, `ks3/`, `deni_circulars/` |
| **England (`eng`) Raw PDFs** | `../stedding/downloads/british_isles/england/` | **129** PDFs (**116.0 MB**) across `a_level/`, `gcse/`, `gov_policies/`, `lesson_plans/`, `statistics/` |
| **Wales (`wls`) / Scotland (`sct`) / Crown (`im`,`je`,`gg`)** | `../stedding/downloads/british_isles/{wales,scotland,isle_of_man,jersey,guernsey}/` | `4` (1.9 MB) / `3` (4.4 MB) / `0` pending ingestion |
| **ROI Scrape Manifests** | `../stedding/downloads/british_isles/republic_of_ireland/{scrape_manifest.duckdb,key_curriculum_endpoints.parquet}` | `main.curriculum_endpoints` (`19,666` rows, `4,469` PDFs), `main.scrape_files` (`16,650` rows) |
| **British Isles Corpus Manifest** | `../stedding/lakehouse/british_isles_corpus_manifest.duckdb` | `corpus_manifest.british_isles_pdfs` (`5,194` rows: `ie=5,006`, `en=125`, `ni=56`, `wl=4`, `sc=3`) |
| **Local Lakehouse & Unified Curriculum DBs** | `../stedding/lakehouse/local_lake.duckdb` · `data/curriculum_unified.duckdb` | `extracted_documents` (`2`), `ie_documents` (`1`), `ni_documents` (`1`), `education.subjects` (`720`); `curriculum_pdfs` (`26`), `pdf_extracted_text` (`14` `paddleocr-v4` rows) |
| **NI + ROI Secondary Lakehouse** | `data/ni_roi_secondary_lakehouse.duckdb` | `roi_corpus_manifest` (`19,167`), `ni_secondary_documents` (`72`), `document_chunks` (`1,765`), `english_deep_dive` (`30`), `cross_border_equivalency` (`56`), `subject_registry` (`126`) |
| **Local LanceDB Indexes** | `../stedding/lakehouse/lancedb/` | `deep_research_chunks.lance`, `leabharlann_chunks.lance` *(ROI LC/JC PDF chunks pending dedicated index)* |

- **Honest 4-Layer ROI Processing Status (2026-12-21):** Layer 0 Raw Disk (`5,003` hashed; `raw_only=3,528`) → Layer 1 Classical OCR (`PyMuPDF`/`pymupdf4llm`, `docling-serve` `:5001`, `paddleocr` `:8891`, `tesseract` `:8889`, `unstract` `:8002`; `classical_ocr_done=4`) → Layer 2 Local Multimodal VLM (`vlm_pending=1,471`, `vlm_done=0` pending Tier-1 weight download) → Layer 3 Structured Pydantic v2 + HF Transformers (`structured_extracted=0`).
- **Scrapers:** `dlt_sources/british_isles/{republic_of_ireland,northern_ireland,england}/education/`, `ncca_root_pdfs.py`, and shared `dlt_sources/british_isles/_cross/curriculum_schemas.py`.

### 5.3 Subject Bundles, Archetypes & Observability Python API

A **Subject Bundle** groups PDFs by `(jurisdiction, stage, subject, level, language, year)` across 9 canonical slots (`syllabus_spec`, `exam_paper`, `marking_scheme`, `chief_examiner`, `teacher_guidelines`, `sample_deferred`, `practical_brief`, `experiment_guide`, `circular`) and assigns **Extraction Archetypes** (`LC:geography` → `written_exam`, `geospatial_maps` [20 files, `8/10/2/0`, 100% core]; `LC:chemistry` → `written_exam`, `experiment_lab` [17 files, `12/4/0/1`, missing `experiment_guide`, `marking_scheme`]; `LC:mathematics` → `written_exam`, `computational` [17 files, `6/10/0/1`]; `LC:gaeilge` → `written_exam`, `oral_aural` [47 files, `41/5/0/1`]; `LC:computer_science` → `written_exam`, `computational`, `practical_project` [11 files, `3/8/0/0`]).

```python
from notebooks._shared.pdf_observability import (
    scan_jurisdiction_pdfs,
    build_subject_bundle_matrix,
    classify_subject_archetype,
    find_missing_bundle_slots,
    render_bundle_completeness_svg,
)

inv = scan_jurisdiction_pdfs("../stedding/downloads/british_isles", subnation="ie")
matrix = build_subject_bundle_matrix(inv, jurisdiction="ie")
gaps = find_missing_bundle_slots(matrix)
svg_html = render_bundle_completeness_svg(matrix, title="ROI Subject Bundle Completeness")
```

For interactive inspection and local VLM-vs-Docker comparisons, open `notebooks/colab/07_roi_lc_jc_e2e_pdf_observability.ipynb` (Stages 0–6), verify `unsloth studio -p 8888`, `curl -sf http://127.0.0.1:5001/health` (`docling-serve`), and `curl -sf http://127.0.0.1:8091/capabilities` (`ocr-router`), and compare sample paths returned by `pdf_corpus_stocktake.py`.

---

## 6. Meaisínfhoghlaim v3/v5 OCR/HTR Operator Surface & Quickstart

The **Meaisínfhoghlaim v5** umbrella spec wires the AI/ML & OCR/HTR quadrant (`meaisinfhoghlaim/`) to the BIEP v3 operator surface across a 7-phase rollout:
1. **Phase 1:** Canonical operator entrypoints (`mise run meaisin:v3:setup` + `mise run meaisin:v3:status`)
2. **Phase 2:** 24 OCR/VLM models wired into MotherDuck Dives + Dagster assets
3. **Phase 3:** 7 document converters wired into MotherDuck Dives + Dagster assets
4. **Phase 4:** Unified operator documentation
5. **Phase 5:** Pydantic v2 + HF Transformers Test blocks (`meaisinfhoghlaim/ocr/ensemble/tests.py`) for the 4-path OCR ensemble + RAGAS BIEP ensemble + 24-model v4 registry
6. **Phase 6:** 12 specialist agents (`Root`, `Curriculum`, `Translation`, `Corpus`, `Geospatial`, `Statistics`, `Research`, `Curriculum Comparison`, `Bunchloch Research`, `AG-UI Curriculum`, `Site Analysis`, plus 12th fleet specialist) wired into MotherDuck Dives + Dagster assets
7. **Phase 7:** OpenSpec specs (`meaisin-v3-operator-surface` + `meaisin-24-ocr-models`)

### 6.1 First-30-Minutes Quickstart & Canonical Entrypoints

Prerequisites: **Python 3.12+**, **`mise`**, **`uv`**, and optional Metal/CUDA acceleration (falls back to CPU).

```bash
# 1. Bootstrap & run automated 7-step setup (Python >=3.12 check, optional GPU check,
#    cic:meaisin:registry-audit, cic:meaisin:hf-watchdog, cic:ocr:test, openspec validation, lint:skills)
mise install && uv sync
mise run meaisin:v3:setup

# 2. Inspect live status (24 OCR/VLM models x 4 backends, 7 converters, RAGAS + 4-path ensemble, 12 agents, 31 mise tasks)
mise run meaisin:v3:status

# 3. Run per-model 4-path OCR ensemble entrypoint (Path 1 Docling->Pydantic v2 + HF Transformers, Path 2 Docling->Unstract,
#    Path 3 qwen3-vl-8b image, Path 4 gemma-4-26B-A4B image -> RAGAS biep_extraction_consensus vote)
mise run meaisin:ocr:test:deepseek-ocr-2

# 4. Run per-converter entrypoint (e.g., IBM Docling DocTags XML) & OCR evaluation harness
mise run meaisin:converter:test:docling
mise run cic:ocr:test
mise run cic:meaisin:registry-audit
mise run cic:meaisin:hf-watchdog

# 5. Verify unified 43-component Python registries (24 models + 7 converters + 12 agents)
python3 -c "from meaisinfhoghlaim.models.registry import VISION_MODELS; print(len(VISION_MODELS))"
python3 -c "from meaisinfhoghlaim.document_factory import CONVERTERS; print(len(CONVERTERS))"
python3 -c "from agents.meaisinfhoghlaim.registry import AGENTS; print(len(AGENTS))"
```

### 6.2 Troubleshooting Quick Reference

| Symptom | Resolution |
| :--- | :--- |
| `mise run meaisin:v3:setup` fails at registry audit | Inspect `python3 -c "from meaisinfhoghlaim.models.registry import VISION_MODELS; print(len(VISION_MODELS))"` |
| `mise run meaisin:v3:setup` fails at HF watchdog | Verify Unsloth Studio (`:8888`) or the `llama-swap` service is reachable |
| `mise run meaisin:ocr:test:<model>` fails | Confirm `<model>` is in `VISION_MODELS` and `model.available` is `True` |
| `mise run meaisin:converter:test:<converter>` fails | Confirm `<converter>` is in `CONVERTERS` and its optional dependencies are installed |
| A Pydantic v2 + HF Transformers `Extract*` function raises `ValidationError` | Run `cd schemas_src && uv run schemas_src.cli test` against the function's `Test` block (Section 4.2) |

---

## 7. Meaisínfhoghlaim Architecture: 11 Sub-Packages, 24 OCR/VLM Client & 7 Converters

### 7.1 The 11 Sub-Packages (`meaisinfhoghlaim/` — 72 Python Files, ~23.9k LOC)

| Sub-package | Files | Key Modules & Responsibility |
| :--- | ---: | :--- |
| **`alignment`** | 9 | `aligner.py` (text alignment), `colpali_aligner.py` (ColPali multimodal aligner), `canuint_exporter.py` (Canúint intonation audio exporter), `character_interpolator.py`, `dataset_generator.py`, `export.py`, `irish_g2p.py` (Irish grapheme-to-phoneme) |
| **`backends`** | 4 | `adapters.py` (LiteLLM, MLX, Transformers, Llama-Swap, Docling, Unstract adapters), `gaelic_metrics.py`, `author_archive_ocr.py` |
| **`config`** | 2 | Base runtime configuration |
| **`datasets`** | 4 | `line_segmentation.py`, `irish_processing.py`, `irish_htr_dataset.py` |
| **`document_factory`** | 12 | `pdf_factory.py` (custom PDF generator), `format_detectors.py`, and `converters/` (**7 canonical converters**: `docling` [IBM Docling DocTags XML], `marker` [Marker PDF], `unstructured` [Unstructured.io], `deepseekocr` [DeepSeek OCR], `pymupdf4llm` [PyMuPDF4LLM], `curriculum_document` [custom Cianfhoghlaim], `pdf_factory`) |
| **`evaluation`** | 5 | `run_evaluation.py`, `ragas_pipeline.py`, `ragas_biep_ensemble.py` (RAGAS BIEP consensus voting), `compare.py` |
| **`federated`** | 2 | `irish_ocr_federated.py` (Irish OCR federated training pipeline) |
| **`models`** | 5 | `registry.py` (24 OCR/VLM v4 registry), `model_registry.py` (`MODEL_REGISTRY`), `routing.py`, `ci/hf_watchdog.py` |
| **`ocr`** | 4 | `ensemble/ensembled_extractor.py` (4-path OCR ensemble: Pydantic v2 + HF Transformers + Unstract + `qwen3-vl` + `gemma-4-26B-A4B`), `models/registry.py` (back-compat shim) |
| **`process`** | 7 | `llm_router.py`, `irish_document_scanner.py`, `transcript_aligner.py`, `dialect_classifier.py`, `canuint_audio_slicer.py`, `ensemble_gradio.py` |
| **`quality`** | 4 | `content_quality.py`, `completeness.py`, `canuint_validator.py` |
| **`training`** | 12 | `modal_finetune/{finetune_irish,embed_batch}.py`, `training/{htr_training,llm_training,unsloth_config,unsloth_trainer}.py` (Modal + Unsloth ICS/IR/OCR fine-tuning) |

### 7.2 Invoking the 24 OCR/VLM Models Across 4 Backends

`meaisinfhoghlaim.models.registry` organizes **24 OCR/VLM entries across 4 `ModelBackend`s**:
- **`LITELLM` (1):** `uccix-llama2-13b` (proxied via `litellm.cianfhoghlaim.ie:4000`)
- **`MLX` (4):** `granite-docling-258M`, `dots-ocr`, `deepseek-ocr-2`, `gemma-4-E2B` (Apple Silicon MLX)
- **`TRANSFORMERS` (6):** `deepseek-ocr-2`, `olmocr-2-7b-1025`, `molmo2-4b`, `molmo2-8b`, `uccix-mistral-24b`, `uccix-llama-3.1-8b`
- **`LLAMASWAP` (13):** Unsloth GGUF family (`ghcr.io/mostlygeek/llama-swap:v166` / native Unsloth Studio `:8888`), plus registry keys `docling-serve`, `gemma-3-4b`, `glm-4.6v-flash`, `internvl3-8b`, `llama-3.2-vision-11b`, `paddleocr-vl-1.6`, `qwen3-vl-30b-a3b`, `qwen3-vl-4b`, `qwen3-vl-8b`, `qwen3.6-27b-mtp`, `unstract-api`, and Gemma 4 GGUF variants.
- **`ModelCapability` enum values:** `DENSE_OCR`, `GROUNDING`, `TABLES`, `LATEX`, `REASONING`, `MATH`, `MULTILINGUAL`, `GAELIC`, `DIAGRAM`, `DOCLING_LAYOUT`, `UNISTRUCT_WORKFLOW`.

```python
from pathlib import Path
from meaisinfhoghlaim.models.registry import (
    OCRModel,
    VISION_MODELS,
    ModelBackend,
    ModelCapability,
    ModelRole,
    ClassicalOCRStack,
    all_models,
    all_classical_stacks,
    get_optimal_for_m4,
    select_ocr_backend,
)

for key, model in VISION_MODELS.items():
    print(f"{key}: {model.unsloth_id or model.upstream_id}")

best_m4 = get_optimal_for_m4()
selection = select_ocr_backend(Path("syllabus.pdf"))
```

---

## 8. Meaisínfhoghlaim Storage Layout, MotherDuck Dives & 4-Cadence Cron Schedule

### 8.1 Six-Layer Storage & Asset Topology

1. **Layer 1 — Canonical Model Registry:** `meaisinfhoghlaim/models/registry.py` (`VISION_MODELS`, 24 models + 6 `CLASSICAL_OCR` stacks).
2. **Layer 2 — DuckLake + DuckDB Analytical Namespaces (`md:cianfhoghlaim/education/meaisin.<subpackage>.<model_key>.rows`):**
   - `md:cianfhoghlaim.education.meaisin.models.registry`
   - `md:cianfhoghlaim.education.meaisin.ensemble.<path>.rows`
   - `md:cianfhoghlaim.education.meaisin.evaluation.ragas_results`
   - `md:cianfhoghlaim.education.meaisin.converter.<name>.rows`
   - `md:cianfhoghlaim.education.meaisin.agent.<name>.runs`
3. **Layer 3 — 12 MotherDuck Dives:** `meaisin_ocr_registry_dive`, `meaisin_ensemble_audit_dive`, `meaisin_evaluation_summary_dive`, `meaisin_converter_coverage_dive`, `meaisin_converter_performance_dive`, `meaisin_converter_quality_dive`, `meaisin_agent_registry_dive`, `meaisin_agent_memory_dive`, `meaisin_agent_observability_dive` (+ 3 companion agent dives).
4. **Layer 4 — Dagster Orchestration (~258 assets + checks):**
   - 24 OCR models × (3 assets + 3 checks) = 144 (`{1_ingestion,2_materials,3_model_lifecycle}_meaisin_ocr_vlm_ocr_model_<key>`)
   - 7 converters × (3 assets + 3 checks) = 42 (`{1_ingestion,2_materials,3_model_lifecycle}_meaisin_converter_converter_<name>`)
   - 12 agents × (3 assets + 3 checks) = 72 (`{1_ingestion,2_materials,3_model_lifecycle}_meaisin_agent_agent_<name>`)
5. **Layer 5 — Pydantic v2 + HF Transformers Per-Model Schemas & Tests:** `schemas_src/british_isles/ireland/meaisin/` + `meaisinfhoghlaim/ocr/ensemble/tests.py`.
6. **Layer 6 — CocoIndex v1 Indexing Apps:** `cocoindex_flows/biep_parity/meaisin/` (per-model chunk + embed + LanceDB index).

### 8.2 Four-Cadence Cron Scheduling Policy

| Cadence | Cron (UTC) | Dagster Assets | Triggered `mise` Tasks |
| :--- | :--- | :--- | :--- |
| **Weekly** (Monday 06:00) | `0 6 * * 1` | `meaisin_registry_audit`, `meaisin_hf_watchdog`, `meaisin_lint_skills` (M0 foundation + DriftMonitor) | `meaisin:v3:setup`, `cic:meaisin:registry-audit`, `cic:meaisin:hf-watchdog`, `lint:skills` |
| **Nightly** (00:00) | `0 0 * * *` | `meaisin_ocr_evaluation`, `meaisin_ragas_evaluation`, `meaisin_ensemble_audit` (24 OCR entries + RAGAS BIEP ensemble) | `cic:ocr:test`, `cic:ocr:eval`, `cic:ocr:registry-lint` |
| **Monthly** (1st @ 00:00) | `0 0 1 * *` | `meaisin_{docling,marker,unstructured,deepseekocr,pymupdf4llm,curriculum_document,pdf_factory}_ingestion` | `meaisin:converter:test:<name>` |
| **Event-Driven** (eager) | Sensor / webhook | `meaisin_hf_watchdog` (new HF releases), `meaisin_drift_monitor` (drift events), 12 agent memory/observability runs | `meaisin:agent:test:<name>` |

---

## 9. Meaisínfhoghlaim Operator FAQ

- **How do I add a new OCR/VLM model to the registry?**
  1. Add an `OCRModel(...)` entry (`key`, `name`, `unsloth_id`, `mlx_id`, `upstream_id`, `backend`, `capabilities`, `m4_max_48gb_fit`, `available`) in `meaisinfhoghlaim/models/registry.py` (and `MODEL_REGISTRY` if cross-platform).
  2. Wire the inference adapter under `meaisinfhoghlaim/backends/` (`llama_swap.py`, `mlx.py`, etc.).
  3. Add a `test <function_name> { ... }` block in Pydantic v2 + HF Transformers.
  4. Run `cd schemas_src && uv run schemas_src.cli generate && uv run schemas_src.cli test`.
- **How do I add a new document converter?**
  1. Create `meaisinfhoghlaim/document_factory/converters/<name>_converter.py` implementing `class <Name>Converter` with `.convert(pdf_path)`.
  2. Re-export in `meaisinfhoghlaim/document_factory/converters/__init__.py`.
  3. Register in `CONVERTERS` inside `meaisinfhoghlaim/document_factory/__init__.py` and run converter tests (`mise run meaisin:converter:test:<name>`).
- **How do I add a new scanner domain (filesystem + language)?**
  1. Add DLT sources at `dlt_sources/<domain>/<source>.py`.
  2. Add generic Dagster assets at `orchestration/defs/2_materials/<domain>_pipelines/generic_<domain>_assets.py`.
  3. Add the monthly MotherDuck Flight at `motherduck/flights/<domain>_monthly_sync_flight.py` and Dive at `motherduck/dives/<domain>_sources_overview_dive.py` (see [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md)).
- **How do I add a new agent to the 12-agent fleet?**
  1. Add `agents/meaisinfhoghlaim/<name>.py` subclassing the canonical `Agent` base class.
  2. Register `<name>` in `AGENTS` inside `agents/meaisinfhoghlaim/registry.py`.
  3. Register tools in the Tool registry and run `mise run meaisin:agent:test:<name>`.
- **How do I add a new changeset-detection sensor?**
  Add `orchestration/sensors/<source>_sensor.py` using `@sensor` + `SensorEvaluationContext` with an incremental cursor returning `RunRequest(run_key=..., tags={...})`; the orchestration walker auto-discovers it.
- **How do I add a new Infisical secret?**
  Add the key to `.infisical.env` (never hand-edit `.env`) and run `mise run secrets:init` (`scripts/init-vault.ts`); details in [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md).
- **How do I roll back a Meaisínfhoghlaim change or report a bug?**
  `git revert <commit-hash>` (for clean local rebuilds, remove `.venv/`, `schemas_src/`, and `.archive/meaisinfhoghlaim/`, then re-run `mise run meaisin:v3:setup`). File issues with the `meaisin` label at `https://github.com/cianfhoghlaim/cianfhoghlaim/issues` attaching `mise run meaisin:v3:status` output.
