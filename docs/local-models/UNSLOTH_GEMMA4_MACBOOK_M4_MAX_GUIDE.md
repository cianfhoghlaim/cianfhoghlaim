# Unsloth Studio & Local Models Guide — MacBook Pro M4 Max (48 GB)

> **Audit date:** 2026-12-21  
> **Host:** `bunchloch` — MacBook Pro (`Mac16,5`, `MX313B/A`), Apple M4 Max (16-core CPU: 12P + 4E), 48 GB Unified Memory  
> **Canonical architecture:** 3-Tier Google AI Ultra (`Gemini 4 Carbon / Neon / Hydrogen`) → Vertex AI (`gemini-3.5-flash`) → **Local Unsloth Studio Gemma 4 (`:8888/v1` on Metal GPU)**

---

## 1. Executive Summary & Exact Hardware Budget

### Live Hardware & Disk Snapshot (Verified 2026-12-21)

| Metric | Verified Value | Operational Meaning |
| :--- | :--- | :--- |
| **Model** | MacBook Pro (`Mac16,5`, `MX313B/A`) | Apple Silicon M4 Max |
| **CPU** | 16 cores (12 Performance, 4 Efficiency) | Strong fallback for tokenization, DuckDB, and light CPU OCR |
| **Unified Memory** | **48 GB** (`51,539,607,552` bytes) | Shared between CPU, macOS, Docker VM, and Metal GPU |
| **Safe Metal GPU Budget** | **~36 GB** (recommended cap) | Reserves ~12 GB for macOS, IDE, Docker Desktop, DuckDB/LanceDB |
| **Internal APFS Disk (`/System/Volumes/Data`)** | **926 GiB total / 890 GiB used / 11 GiB free (99% full)** | **CRITICAL BLOCKER:** You cannot download `gemma-4-26B-A4B` (~14–16 GB) onto the internal SSD until you free ≥25–40 GB or mount an external NVMe SSD |
| **Mounted Volumes (`/Volumes/`)** | `Macintosh HD`, `.timemachine`, `Disk Inventory X 1.3` | **No external SSD is currently mounted** |

### External SSD Strategy (Required Before Tier 1+ Downloads)

Because `/System/Volumes/Data` has only **11 GiB free**, treat local model weights as external-SSD assets until internal space is reclaimed:

1. **Immediate relief (if staying on internal SSD):** Reclaim at least 25–40 GB first (note: `~/.cache/huggingface/hub/models--BAAI--bge-m3` is 4.3 GB, `stedding/downloads` is 14 GB, `stedding/comics` is 6.3 GB, `stedding/backups` is 4.1 GB — inspect before deleting anything).
2. **Recommended long-term layout (external APFS NVMe SSD, e.g. `/Volumes/ModelsSSD`):**
   ```bash
   export HF_HOME="/Volumes/ModelsSSD/huggingface"
   export LLAMA_SWAP_CACHE_DIR="/Volumes/ModelsSSD/gguf"
   export TORCH_HOME="/Volumes/ModelsSSD/torch"
   ```
   Move `~/.cache/huggingface` and point `scripts/download_unsloth_models.py --cache-dir /Volumes/ModelsSSD/gguf` there.
3. **Why not Docker volumes for weights?** Docker Desktop on macOS runs inside a Linux VM with **no Metal GPU passthrough** (documented in `bonneagar/stacks/llama-swap/compose.yaml` and `bonneagar/stacks/unsloth-serve/compose.yaml`). Keep GGUFs on the host filesystem and run **Unsloth Studio natively on macOS** (`unsloth studio -p 8888`) for real Metal GPU acceleration.

---

## 2. Master Local Model Inventory Table

All rows below are grounded strictly in the repository's registries and configs:
- `packages/model-registry/src/cianfhoghlaim/model_registry/__init__.py` (re-export bridge)
- `meaisinfhoghlaim/models/model_registry.py` (`MODEL_REGISTRY`, 7 families)
- `meaisinfhoghlaim/models/registry.py` (`VISION_MODELS`, `TEXT_MODELS`, `CLASSICAL_OCR`)
- `packages/model-registry/src/cianfhoghlaim/model_registry/offline_registry.py` (air-gapped `stedding/` overrides)

> **Size legend:** `(verified)` = measured on disk via `du -sh`; `(est.)` = typical Hugging Face / GGUF download estimate for the stated quant, **not yet downloaded on this machine**.  
> **Why MoE `gemma-4-26B-A4B` is fast on M4 Max:** Although all ~26.5B parameters (~14–16 GB at `UD-Q4_K_XL` / `Q4_K_M`) **must sit in unified memory**, only **~4B parameters activate per token**. Memory capacity is governed by total weights, while token-generation speed behaves like a ~4B dense model.

### 2.1 Primary LLM / MoE & Reasoning (`text_llm`)

| Registry Key / Alias | Exact HF / GGUF Model ID & Quant | Approx Download (GB) | Running RAM / Metal VRAM (weights + KV) | Co-Run on 48 GB? | Exact Project Wiring |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gemma-4-26b-a4b` / `UnslothGemma4` | `unsloth/gemma-4-26B-A4B-it-GGUF` (`UD-Q4_K_XL` / `Q4_K_M` + `mmproj-F16`) | ~14–16 GB (est.) *(repo notes cite ~14 GB)* | **8k:** ~18–20 GB · **32k:** ~20–23 GB · **128k:** ~25–30 GB (with `q8_0` KV) | **Solo heavy model** (ok alongside `embeddinggemma-2` + Docker LiteLLM; **do NOT** co-run with Flux/DiffusionGemma or QLoRA) | `MODEL_REGISTRY["gemma-4-26b-a4b"]`, `baml_src/clients.baml` (`UnslothGemma4`, `OfflineLocalTextDirect`), `baml_src/clients/local_unsloth.baml` (`LlamaSwapClient`, `LlamaSwapReasoningClient`), `packages/model-registry/.../offline_registry.py`, `bonneagar/stacks/unsloth-serve/compose.yaml`, `meaisinfhoghlaim/models/llama_swap_config.yaml` |
| `gemma-4-12b` / `LlamaSwapExtractionClient` | `unsloth/gemma-4-12B-it-GGUF` (`Q4_K_M` / `UD-Q4_K_XL` + `mmproj-F16`) | ~7–8 GB (est.) *(repo notes cite ~7 GB)* | **8k:** ~9–10 GB · **32k:** ~11–13 GB · **128k:** ~16–19 GB | **Yes**, with embedder + Docling (`8G` limit) | `MODEL_REGISTRY["gemma-4-12b"]`, `meaisinfhoghlaim/models/registry.py` (`gemma-4-12B`), `baml_src/clients/local_unsloth.baml` (`LlamaSwapExtractionClient`), `meaisinfhoghlaim/models/llama_swap_config.yaml` |
| `gemma-4-e4b` / `UnslothGemma4Light` | `unsloth/gemma-4-E4B-it-GGUF` (`UD-Q4_K_XL` / `Q4_K_M` + `mmproj-F16`) | ~5 GB (est.) *(**395 MB partial** on disk)* | **8k:** ~6–7 GB · **32k:** ~8–9 GB · **128k:** ~11–13 GB | **Yes**, easily with embedder + Docling + Docker | `MODEL_REGISTRY["gemma-4-e4b"]`, `baml_src/clients.baml` (`UnslothGemma4Light`, `OfflineLocalVisionDirect`), `packages/model-registry/.../offline_registry.py` (default offline vision model), `meaisinfhoghlaim/models/llama_swap_config.yaml` |
| `gemma-4-e2b` | `unsloth/gemma-4-E2B-it-GGUF` / `mlx-community/gemma-4-e2b-it-4bit` | ~3 GB (est.) *(repo notes cite ~3 GB)* | **8k:** ~4 GB · **32k:** ~5–6 GB · **128k:** ~7–8 GB | **Yes**, edge/always-on | `MODEL_REGISTRY["gemma-4-e2b"]`, `meaisinfhoghlaim/models/registry.py` (`gemma-4-E2B`, `select_ocr_backend` for PDFs `<5 MB`), `meaisinfhoghlaim/models/llama_swap_config.yaml` |
| `uccix-mistral-24b` | `ReliableAI/UCCIX-Mistral-24B` (transformers; no Unsloth GGUF yet) | ~48 GB fp16 / ~14–16 GB 4-bit (est.) | 4-bit: ~18–22 GB (8k–32k) *(fp16 won't fit)* | Only if quantized 4-bit & solo | `MODEL_REGISTRY["uccix-mistral-24b"]`, `meaisinfhoghlaim/models/registry.py` (`languages=["ga"]`) |
| `uccix-llama-3.1-8b` | `ReliableAI/UCCIX-Llama-3.1-8B` (transformers) | ~16 GB fp16 / ~5 GB 4-bit (est.) | 4-bit: ~7–9 GB (8k–32k) | **Yes** (at 4-bit) | `MODEL_REGISTRY["uccix-llama-3.1-8b"]`, `meaisinfhoghlaim/models/registry.py` (`languages=["ga"]`) |
| `gemma-3-27b-it` / `gemma-2-9b` | `unsloth/gemma-3-27B-it-GGUF` / `unsloth/gemma-2-9b` | ~16–17 GB / ~5.5 GB (est.) | Dev-profile benchmark baselines | Swap via Studio | `MODEL_REGISTRY` (`profile="dev"` only) |
| `qwen3.6-35b-a3b` *(inactive)* | `Qwen/Qwen3.6-35B-A3B` (`vllm_sglang`, `available=False`) | ~18–24 GB (est.) | ~18–24 GB+ VRAM | **No** — do not co-run with `26B-A4B` | `MODEL_REGISTRY["qwen3.6-35b-a3b"]` (opt-in Zone B only; disabled) |

> **Tombstoned (do not download):** `qwen3.8-27b`, `qwen3.8-2.4t-a95b`, `deepseek-v4-pro`, `deepseek-v4-flash`, `kimi-k2.7-code`, `kimi-k3`, `nemotron-3.5-lightning-30b-a3b`, `muse-glimmer-30b`, `minimax-m2.5`, `magistral-small-2509`, `qwen3.6-27b-mtp`, `qwen3.7-plus`, `qwen3-coder-next`, `uccix-llama2-13b`, `minimax-m3`, `kimi-k2.6`, `glm-5.1`. All redirect to Gemini 4 Carbon/Neon/Hydrogen or Gemma 4 (`26B-A4B` / `E4B`) in `MODEL_REGISTRY._LEGACY_ROLE_REDIRECTS`.

### 2.2 Multimodal Vision / OCR / HTR (`ocr_vision`)

| Registry Key / Alias | Exact HF / GGUF Model ID & Quant | Approx Download (GB) | Running RAM / Metal VRAM | Co-Run on 48 GB? | Exact Project Wiring |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gemma-4-26b-a4b-vision` / `comic-scholarship-vlm` / `xmen-scene-vlm` / `syllabus-diagram-vlm` | `unsloth/gemma-4-26B-A4B-it-GGUF` + `mmproj-F16.gguf` | Shared with `gemma-4-26b-a4b` (~14–16 GB est., plus ~0.8–1.2 GB `mmproj`) | **8k–32k:** ~20–24 GB (with vision encoder) | Solo heavy model (shares weights with text role) | `baml_src/clients.baml` (`UnslothGemma4Vision`, `LocalVisionGemma4`), `dlt_sources/raw_files/leaving_cert_source.py` (`GAEILGE_MODEL_KEY`), `dlt_sources/raw_files/_htr_ensemble.py`, `dlt_sources/british_isles/republic_of_ireland/education/lcga_exam_papers.py`, `dlt_sources/media_comics/comics/*/source.yaml`, `dlt_sources/api_sources/tg4_player_shows.py` |
| `hades-boon-vlm` / `media-descriptor-vlm` / `sol-particle-companion-vlm` / `gemma-4-e4b-vision` | `unsloth/gemma-4-E4B-it-GGUF` + `mmproj-F16.gguf` | Shared with `gemma-4-e4b` (~5 GB est., plus ~0.6–0.9 GB `mmproj`) | **8k–32k:** ~7–10 GB | **Yes** | `MODEL_REGISTRY` (`ocr_vision`), `packages/model-registry/.../offline_registry.py` (`OFFLINE_VISION_CLIENTS`), `baml_src/clients.baml` (`HadesBoonClient`, `ComicParticleClient`, `GbaMagicClient`) |
| `gemma-4-12b-vision` | `unsloth/gemma-4-12B-it-GGUF` + `mmproj-F16.gguf` | Shared with `gemma-4-12b` (~7–8 GB est.) | **8k–32k:** ~11–14 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `meaisinfhoghlaim/models/llama_swap_config.yaml`, `dlt_sources/media_comics/comics/*/source.yaml` (`vlm_secondary`) |
| `granite-docling-258M` | `ibm-granite/granite-docling-258M-mlx` (or upstream) | ~0.5–1.0 GB (est.) | ~1–2 GB | **Yes** (always-on) | `meaisinfhoghlaim/models/registry.py`, `bonneagar/stacks/mlx-omni/` (default model on `:10240`) |
| `paddleocr-vl-1.6` | `PaddlePaddle/PaddleOCR-VL-1.6-GGUF` (958.6M) | ~0.7–1.2 GB (est.) | ~2–3 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `meaisinfhoghlaim/models/llama_swap_config.yaml` (`:8091`) |
| `dots-ocr` | `mlx-community/dots.ocr-4bit` (3.0B) | ~2 GB (est.) | ~3–5 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `bonneagar/stacks/dots-ocr/` (`:8001`) |
| `molmo2-4b` / `molmo2-8b` | `allenai/Molmo2-4B` / `allenai/Molmo2-8B` (transformers) | ~10 GB / ~17 GB fp16 (est.) | `molmo2-8b`: ~10–12 GB (4-bit) or ~18 GB (fp16) | `molmo2-8b` swap with `26B-A4B` | `meaisinfhoghlaim/models/registry.py` (`select_ocr_backend` for marking schemes & high image density) |
| `olmocr-2-7b-1025` | `allenai/olmOCR-2-7B-1025` (8.3B, Qwen2.5-VL base) | ~16 GB fp16 (est.) | ~18 GB (bf16) / ~6–8 GB (4-bit) | Swap with `26B-A4B` | `meaisinfhoghlaim/models/registry.py`, `bonneagar/stacks/olmocr/` |
| `internvl3-8b` | `unsloth/InternVL3-8B-GGUF` (8.5B) | ~5–6 GB `Q4_K_M` (est.) | ~7–9 GB | **Yes** | `meaisinfhoghlaim/models/registry.py` |
| `gemma-3-4b` *(legacy)* | `unsloth/gemma-3-4b-it-GGUF` | ~2.5–3.5 GB (est.) | ~4–5 GB | **Yes** | `meaisinfhoghlaim/models/registry.py` (prefer `gemma-4-E4B`) |

### 2.3 Classical OCR & Layout Engines (`CLASSICAL_OCR` Docker Stacks)

| Stack Key | Image / Service & Port | Approx Image / Cache Size | Running RAM Limit | Co-Run on 48 GB? | Exact Project Wiring |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `docling-serve` | `ghcr.io/ds4sd/docling-serve:v0.4.0` (`:5001` in `compose.yaml`) | ~3–5 GB Docker image (est., bakes EasyOCR + layout models) | Capped at **`8G`**, 4 CPUs in `compose.yaml` | **Yes** (if `26B-A4B` uses ≤32k ctx) | `bonneagar/stacks/docling-serve/compose.yaml`, `baml_src/clients/ocr_ensemble.baml` (`Docling`), `baml_src/clients.baml` (`DoclingEnsembleClient`) |
| `unstract` | `docker.io/unstract/api:latest` (`:8002` in `CLASSICAL_OCR`, `:8000` in `ocr_ensemble.baml`) | ~2–4 GB (est.) | ~2–4 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `baml_src/clients/ocr_ensemble.baml` (`Unstract`), `baml_src/clients.baml` (`UnstractEnsembleClient`) |
| `paddleocr` | `docker.io/paddlepaddle/paddleocr:latest` (`:8891`) | ~2–3 GB (est.) | ~2–3 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `bonneagar/stacks/paddleocr/` |
| `tesseract` / `tesseract-shadow` | `docker.io/tesseractshadow/tesseract4re:latest` (`:8889` / `:8890`) | ~0.5–1 GB each (est.) | ~0.5–1 GB | **Yes** | `meaisinfhoghlaim/models/registry.py` (note: ports `:8889`/`:8890` overlap with `unsloth-serve` `:8889` & image-gen `:8890` if run simultaneously!) |
| `dots-ocr` (stack) | `docker.io/rednote-hilab/dots.ocr-serve:latest` (`:8001`) | ~3–6 GB (est.) | ~4–6 GB | **Yes** | `meaisinfhoghlaim/models/registry.py`, `bonneagar/stacks/dots-ocr/` |

### 2.4 Embeddings & Rerankers (`embedder`, `rerank`)

| Registry Key / Alias | Exact HF Model ID & Dtype | Approx Download (GB) | Running RAM / Metal VRAM | Co-Run on 48 GB? | Exact Project Wiring |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `google/embeddinggemma-2` *(canonical default)* | `google/embeddinggemma-2` (768-d MRL: 768/512/256/128, 8K ctx, **`bfloat16` / `float32` CPU**) | ~1.5–2.5 GB (est.) *(only **72 KB** metadata cached now)* | ~1.5–3 GB (`bfloat16` on MPS) | **Yes**, always-on alongside `26B-A4B` | `MODEL_REGISTRY`, `cocoindex_flows/_shared/_lifespan.py`, `cocoindex_flows/_shared/embedder.py`, `dlt_sources/destinations/lancedb.py` |
| `embeddinggemma-300m` | `unsloth/EmbeddingGemma-300M` (`google/embeddinggemma-300m`) | ~0.6–1.2 GB (est.) | ~1–1.5 GB | **Yes** | `MODEL_REGISTRY["embeddinggemma-300m"]` (`local/unsloth/embeddinggemma-300m`) |
| `BAAI/bge-m3` *(Celtic legacy fallback)* | `BAAI/bge-m3` (1024-d multilingual) | **4.3 GB (verified on disk)** | ~2.5–3.5 GB (fp16/bf16) | **Yes** | `MODEL_REGISTRY["BAAI/bge-m3"]`, `cocoindex_flows/_shared/embedder.py` (automatic fallback if `embeddinggemma-2` fails to load) |
| `BAAI/bge-large-en-v1.5` | `BAAI/bge-large-en-v1.5` (1024-d EN) | ~1.3 GB (est.) | ~1.5–2 GB | **Yes** | `MODEL_REGISTRY["BAAI/bge-large-en-v1.5"]` |
| `all-MiniLM-L6-v2` | `sentence-transformers/all-MiniLM-L6-v2` (384-d) | ~0.09 GB (est.) | ~0.2–0.4 GB | **Yes** | `MODEL_REGISTRY["all-MiniLM-L6-v2"]` |
| `BAAI/bge-reranker-v2-m3` *(local rerank fallback)* | `BAAI/bge-reranker-v2-m3` (`CrossEncoder`) | ~2.2 GB (est.) | ~2.5–3 GB | **Yes** | `cocoindex_flows/_shared/reranker.py` (`RERANK_PROVIDER=local` fallback when `MODEL_REGISTRY.resolve("rerank")` isn't overriding) |
| `jina-reranker-v2-base-multilingual` | `jinaai/jina-reranker-v2-base-multilingual` (API default) | Cloud API (0 GB local) | 0 GB | **Yes** | `MODEL_REGISTRY` (`rerank` default), `cocoindex_flows/_shared/reranker.py` |

### 2.5 Speech / TTS / ASR for Irish & Celtic Dialects (`voice`)

| Registry Key / Alias | Exact HF Model ID | Approx Download (GB) | Running RAM / Metal VRAM | Co-Run on 48 GB? | Exact Project Wiring |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `chatterbox` | `ResembleAI/chatterbox` | ~2–4 GB (est.) | ~3–5 GB | **Yes** (not with Flux) | `MODEL_REGISTRY["chatterbox"]`, `agents/api/_cianfhoghlaim_api/services/chatterbox.py`, `tts_router.py` |
| `facebook/mms-tts-gle` / `cym` / `gla` | `facebook/mms-tts-{gle,cym,gla}` (`VitsModel`, `ga`/`cy`/`gd`) | ~0.15 GB each (est.) | ~0.5 GB each | **Yes** | `agents/api/_cianfhoghlaim_api/services/tts_router.py` (Connacht/Munster/Ulster/ga/cy/gd) |
| `orpheus-tts-3b` | `unsloth/orpheus-3b-0.1-ft-unsloth-bnb-4bit` (`canopyai/orpheus-3b-0.1-ft`) | ~2–3 GB 4-bit (est.) | ~3–5 GB | **Yes** (swap with `26B-A4B` if tight) | `MODEL_REGISTRY["orpheus-tts-3b"]` (`local/unsloth/orpheus-3b-0.1-ft`) |
| `sesame-csm-1b` | `unsloth/Sesame-CSM-1B` (`sesame/csm-1b`) | ~2 GB (est.) | ~2.5–3.5 GB | **Yes** | `MODEL_REGISTRY["sesame-csm-1b"]` (`local/unsloth/sesame-csm-1b`) |
| `aba-tts` | `cianchek/aba-tts` (`ga`) | ~0.5–1.5 GB (est.) | ~1–2 GB | **Yes** | `MODEL_REGISTRY["aba-tts"]` |
| `whisper-large` | `openai/whisper-large-v3` | ~3.1 GB (est.) | ~4–6 GB | **Yes** (with `E4B`; tight with `26B-A4B` + Docker) | `MODEL_REGISTRY["whisper-large"]` (`voice`/`asr`) |
| `wav2vec2-irish` | `cianchek/wav2vec2-large-xlsr-irish` (`ga`) | ~1.2 GB (est.) | ~1.5–2 GB | **Yes** | `MODEL_REGISTRY["wav2vec2-irish"]` (`voice`/`asr_irish`) |

### 2.6 Local Image / Diagram Generation (`image_gen` — `:8890`)

| Registry Key / Alias | Exact HF / GGUF Model ID | Approx Download (GB) | Running RAM / Metal VRAM | Co-Run on 48 GB? | Exact Project Wiring |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `local/image/svg-diagram-bilingual` | `cianfhoghlaim/svg-diagram-bilingual` (deterministic renderer) | <0.1 GB (code) | Negligible | **Yes** | `MODEL_REGISTRY`, `baml_src/clients/image_gen.baml` (`ImageGenBilingual`) |
| `local/image/flux2-dev` | `black-forest-labs/FLUX.2-dev` | ~20–30 GB+ (est., quantized ~12–18 GB) | **~18–28 GB+** | **No** — never co-run with `26B-A4B` | `MODEL_REGISTRY`, `baml_src/clients/image_gen.baml` (`ImageGenDefault`, `InvokeAILocalImageGen`) |
| `local/image/diffusiongemma-26b-a4b` | `unsloth/diffusiongemma-26B-A4B-it-GGUF` | ~14–18 GB (est.) | **~18–24 GB+** | **No** — swap with `gemma-4-26B-A4B` | `MODEL_REGISTRY` (`local/image/diffusiongemma-26b-a4b`) |
| `local/image/z-image-turbo` | `stabilityai/z-image-turbo` | ~6–12 GB (est.) | ~8–14 GB | **No** with `26B-A4B` | `MODEL_REGISTRY`, `baml_src/clients/image_gen.baml` (`ImageGenFast`) |
| `local/image/sdxl` | `stabilityai/stable-diffusion-xl-base-1.0` | ~6.5–7 GB (est.) | ~8–12 GB | **No** with `26B-A4B` | `MODEL_REGISTRY`, `baml_src/clients/image_gen.baml` (`ImageGenLegacy`) |
| `local/image/fibo` | `fibonet/fibo` | ~4–8 GB (est.) | ~6–10 GB | Tight with `26B-A4B` | `MODEL_REGISTRY`, `baml_src/clients/image_gen.baml` (`ImageGenDiagrams`) |

### 2.7 Fine-Tuning / QLoRA Base (`scripts/train_irish_htr_gemma4.py`)

| Config Preset | Exact Base Model ID | Approx Download (GB) | Running RAM / Metal VRAM | Co-Run on 48 GB? | Exact Project Wiring |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `--lightweight` (default for local M4) | `unsloth/gemma-4-E4B-it-unsloth-bnb-4bit` (`for_celtic_exam_htr`) | ~5–6 GB (est.) | ~10–16 GB (batch=1, grad_accum=8, LoRA r=8) | **Solo** (stop Studio inference during training) | `scripts/train_irish_htr_gemma4.py`, `meaisinfhoghlaim/training/local/unsloth_config.py`, `mise.toml` |
| Primary HTR QLoRA | `unsloth/gemma-4-26B-A4B-it-unsloth-bnb-4bit` | ~15–18 GB (est.) | ~24–34 GB (recommend **Modal H100** via `for_modal_cloud()` instead of local M4) | **Solo** (high OOM risk with Docker running) | `meaisinfhoghlaim/training/local/unsloth_config.py` (`for_gaelic_ocr`, `for_modal_cloud`) |

> **Note:** On Apple Silicon, Unsloth `bnb-4bit` CUDA bitsandbytes kernels do not apply directly to Metal; prefer `UnslothConfig.for_mlx_local()` (`mlx-community/gemma-4-26b-a4b-it-4bit`) or burst to Modal cloud (`for_modal_cloud()`).

---

## 3. What Is Already Downloaded / Cached Locally vs Missing

Verified via `du -sh` and `ls -lh` on 2026-12-21:

### Already On Disk

| Location | Size | Status |
| :--- | :--- | :--- |
| `~/.cache/huggingface/hub/models--BAAI--bge-m3` | **4.3 GB** | ✅ **Complete** (legacy 1024-d Celtic fallback embedder) |
| `~/.cache/huggingface/hub/blobs` | **1.4 GB** | Shared HF hub blobs |
| `~/.cache/huggingface/hub/models--BAAI--bge-small-en-v1.5` | **128 MB** | ✅ Small English embedder |
| `~/.cache/huggingface/hub/models--Snowflake--snowflake-arctic-embed-xs` | **87 MB** | ✅ Tiny embedder |
| `~/.unsloth/` (`studio/` 3.1 GB, `node/` 199 MB, `llama.cpp/` 166 MB, `audio.cpp/` 66 MB, `whisper.cpp/` 1.3 MB) | **3.5 GB** | ✅ **Unsloth Studio runtime installed** (no GGUF weights stored in `~/.unsloth`) |
| `~/.cache/huggingface/hub/models--unsloth--gemma-4-E4B-it-GGUF` | **395 MB** | ⚠️ **Incomplete / Interrupted** (2 `.downloadInProgress` blobs from Dec 18: 174 MB + 221 MB; `snapshots/` does not exist) |
| `~/.cache/huggingface/hub/models--google--embeddinggemma-2` | **72 KB** | ⚠️ **Metadata only** (config/tokenizer files; weights missing) |
| `~/.cache/huggingface/hub/models--unsloth--Qwen3.8-27B-GGUF` | **4 KB** | Tombstoned stub (`.transport.companion` only — safe to ignore/clean) |
| `stedding/models/gguf/` & `stedding/huggingface/` | **0 B** | ❌ **Empty** (no GGUF weights downloaded yet) |

**Total HF cache:** **6.3 GB** · **Total `~/.unsloth` runtime:** **3.5 GB**  
**Missing critical models:** `unsloth/gemma-4-26B-A4B-it-GGUF` (+ `mmproj`), completed `unsloth/gemma-4-E4B-it-GGUF` (+ `mmproj`), and full `google/embeddinggemma-2` weights.

---

## 4. Tiered Setup & Download Plan (Disk-Space & Time Aware)

> **Prerequisite:** Free ≥25 GB on `/System/Volumes/Data` **OR** mount an external APFS NVMe SSD and export `HF_HOME` + `LLAMA_SWAP_CACHE_DIR` before running any download below.

### Tier 1 — Essential Daily Stack (~20–22 GB new download)

Gets you 100% air-gapped `stedding/` vault inference, Tier-3 BAML fallback, and the canonical 768-d embedder:
- `unsloth/gemma-4-26B-A4B-it-GGUF` (`UD-Q4_K_XL` / `Q4_K_M` + `mmproj-F16`) — ~14–16 GB
- `unsloth/gemma-4-E4B-it-GGUF` (`UD-Q4_K_XL` / `Q4_K_M` + `mmproj-F16`) — ~5 GB (resumes/replaces 395 MB partial)
- `google/embeddinggemma-2` (768-d MRL) — ~1.5–2.5 GB

```bash
# 1. Choose cache root (prefer external SSD when mounted)
export LLAMA_SWAP_CACHE_DIR="/Volumes/ModelsSSD/gguf"   # or stedding/huggingface/gguf if disk freed
export HF_HUB_DOWNLOAD_TIMEOUT=600

# 2. Download Gemma 4 primary + light via repo helper
uv run python scripts/download_unsloth_models.py --dry-run
uv run python scripts/download_unsloth_models.py --key gemma-4-26B-A4B --cache-dir "$LLAMA_SWAP_CACHE_DIR"
uv run python scripts/download_unsloth_models.py --key gemma-4-E4B --cache-dir "$LLAMA_SWAP_CACHE_DIR"

# 3. Pre-fetch canonical EmbeddingGemma 2 weights (loads in bfloat16 on MPS)
hf download google/embeddinggemma-2

# 4. Launch native macOS Unsloth Studio (Metal GPU) on :8888
unsloth studio -p 8888

# 5. Verify end-to-end (7-step check against Studio + LiteLLM + Marimo)
UNSLOTH_API_KEY="sk-unsloth-local" LITELLM_MASTER_KEY="$LITELLM_MASTER_KEY" \
  bash scripts/verify-unsloth-serve.sh
```

### Tier 2 — Full Local OCR + RAG Stack (+15–20 GB, ~35–42 GB total)

Adds DocTags layout parsing, local reranking, and Irish/Celtic OCR/TTS specialists:
- `ibm-granite/granite-docling-258M-mlx` (~1 GB)
- `PaddlePaddle/PaddleOCR-VL-1.6-GGUF` (~1 GB)
- `mlx-community/dots.ocr-4bit` (~2 GB)
- `docling-serve:v0.4.0` Docker image (~4 GB, capped at `8G` RAM)
- `BAAI/bge-reranker-v2-m3` (~2.2 GB)
- `facebook/mms-tts-gle`, `mms-tts-cym`, `mms-tts-gla` (~0.5 GB total)
- `openai/whisper-large-v3` (~3.1 GB) + `cianchek/wav2vec2-large-xlsr-irish` (~1.2 GB)

```bash
hf download ibm-granite/granite-docling-258M-mlx
hf download PaddlePaddle/PaddleOCR-VL-1.6-GGUF
hf download mlx-community/dots.ocr-4bit
hf download BAAI/bge-reranker-v2-m3
hf download facebook/mms-tts-gle facebook/mms-tts-cym facebook/mms-tts-gla
```

### Tier 3 — Specialist / External-SSD Stack (+30–60 GB, external SSD mandatory)

- `allenai/Molmo2-8B` (~17 GB) / `allenai/olmOCR-2-7B-1025` (~16 GB)
- `unsloth/diffusiongemma-26B-A4B-it-GGUF` (~14–18 GB) / `black-forest-labs/FLUX.2-dev` (~20–30 GB+)
- `ReliableAI/UCCIX-Llama-3.1-8B` (~16 GB fp16)
- `BAAI/bge-m3` (**already cached — 4.3 GB**; keep only for legacy 1024-d LanceDB tables)
- QLoRA HTR base weights (`unsloth/gemma-4-E4B-it-unsloth-bnb-4bit`) — run on Modal cloud via `UnslothConfig.for_modal_cloud()` if local Metal VRAM is tight.

### Container Wiring (`host.docker.internal:8888/v1`) & Metal Env Flags

| Where | `UNSLOTH_BASE_URL` | Notes |
| :--- | :--- | :--- |
| **macOS Host** (`uv run`, Dagster dev, BAML CLI) | `http://localhost:8888/v1` | `offline_registry.py` auto-rewrites `host.docker.internal` → `localhost` when not inside Docker |
| **Docker Containers** (`litellm`, `dagster`, `hermes`, `openclaw`, `marimo`) | `http://host.docker.internal:8888/v1` | Bridges from Docker Linux VM to native macOS Unsloth Studio Metal server |
| **Native `llama-swap` (host)** | `http://localhost:8080/v1` | Set `LLAMA_NGL=99` for full Metal offload |
| **Docker `llama-swap` (fallback)** | `http://localhost:8080/v1` | Must use `LLAMA_NGL=0` (Linux VM has no Metal passthrough) |

Switch BAML primary model on demand:
```bash
mise run baml:switch-primary gemma-4-26b-a4b   # 100% local Unsloth Studio
mise run baml:switch-primary gemini-3.5-flash-aistudio  # back to Gemini 4 Neon/Tier-1
```

---

## 5. Recommended Remaining-Credits & Workflow Strategy

| Workload | Route To | Why |
| :--- | :--- | :--- |
| **Anything touching `stedding/`** (vaults, private PDFs, legal/identity docs) | **Local Unsloth Gemma 4 (`:8888`) — 100% free / zero-egress** | Enforced automatically by `offline_registry.is_offline_mode(source_path)` |
| Bulk OCR smoke tests, Irish/Gaelic HTR eval loops, Comic/Media descriptor drafts | **Local `gemma-4-E4B` / `gemma-4-26B-A4B`** | Zero API spend; MoE `26B-A4B` runs fast with ~4B active params |
| Bulk embeddings & re-indexing | **Local `google/embeddinggemma-2` (`bfloat16` MPS)** | 768-d MRL Matryoshka, zero API cost |
| High-fan-out parallel sweeps, link checks, YAML migrations, fast classification | **Gemini 4 Hydrogen (`gemini-4-hydrogen-aistudio`)** | Lowest cloud credit burn |
| Production BAML schema extraction, multimodal exam papers, UI/feature coding | **Gemini 4 Neon (`gemini-4-neon-aistudio`)** | Best accuracy/cost balance for structured output |
| Hard architecture, OpenSpec design, security/RBAC/legal reasoning, cross-package refactors | **Gemini 4 Carbon (`gemini-4-carbon-aistudio`)** | Reserve remaining credits for highest-leverage reasoning |

### Concrete Checklist: Legacy Shims & Next Dagster Backfill

1. **Free disk or mount external SSD** (must move off 11 GiB free before pulling `26B-A4B`).
2. **Finish/clean partial HF downloads:** remove the broken Dec 18 `.downloadInProgress` blobs in `~/.cache/huggingface/hub/models--unsloth--gemma-4-E4B-it-GGUF/blobs/` if `hf download` stalls, and remove the empty 4 KB `models--unsloth--Qwen3.8-27B-GGUF/` tombstoned stub.
3. **Align model-ID casing & API key defaults** (found during this audit):
   - `meaisinfhoghlaim/models/registry.py` uses `unsloth/gemma-4-12b-it-GGUF` while `model_registry.py` uses `unsloth/gemma-4-12B-it-GGUF`.
   - `scripts/verify-unsloth-serve.sh` defaults `UNSLOTH_API_KEY=sk-unsloth-local`, whereas `baml_src/clients.baml` / `offline_registry.py` default to `local-unsloth`.
   - `bonneagar/stacks/docling-serve/compose.yaml` binds port **`5001`**, while its `README.md` still says `8100`.
   - `CLASSICAL_OCR` assigns ports `:8889`/`:8890` to `tesseract` / `tesseract-shadow`, colliding with `unsloth-serve` (`:8889`) and `image_gen` (`:8890`) if run together.
4. **Confirm zero-egress guard before running `stedding/` assets:** verify `CIANFHOGHLAIM_OFFLINE_ONLY=1` or that `source_path` contains `stedding/` so `build_baml_client_registry()` overrides all `OFFLINE_TEXT_CLIENTS` and `OFFLINE_VISION_CLIENTS`.
5. **Run the next Dagster backfill:** launch Unsloth Studio (`unsloth studio -p 8888`), pass `scripts/verify-unsloth-serve.sh`, set `CIANFHOGHLAIM_EMBED_MODEL=google/embeddinggemma-2` and `CIANFHOGHLAIM_EMBED_DIM=768`, and run a small subject/partition dry-run before the full backfill.

---

## 6. Practical Pitfalls & Tuning Advice for 48 GB M4 Max

1. **Quantize KV cache at long contexts:** With `gemma-4-26B-A4B` (~14–16 GB weights), an unquantized `f16` KV cache at 128k context can push you over the ~36 GB safe Metal budget into macOS swap. Always use **`q8_0`** (recommended) or **`q4_0`** KV cache quantization for 32k–128k contexts, or cap `-c 32768` as in `meaisinfhoghlaim/models/llama_swap_config.yaml`.
2. **Never load `google/embeddinggemma-2` in `float16`:** `float16` overflows to `NaN` on this model. `cocoindex_flows/_shared/embedder.py` enforces `bfloat16` on MPS/CUDA and `float32` on pure CPU — do not override this to `fp16`.
3. **Never co-run `gemma-4-26B-A4B` + Flux/DiffusionGemma + Docker simultaneously:** `26B-A4B` (~20–24 GB active) + `FLUX.2-dev` (~18–28 GB) + Docker Desktop will exceed 48 GB and cause heavy swapping or Metal OOM crashes. Use Unsloth Studio's **auto-unload / single-loaded-model** behavior or `llama-swap` to swap models cleanly between pipeline stages.
4. **Watch the `stedding/` vs `~/.cache/huggingface` cache split:** `scripts/download_unsloth_models.py` writes to `stedding/huggingface/gguf/` (via `LLAMA_SWAP_CACHE_DIR`), while `hf download` and `sentence-transformers` use `~/.cache/huggingface/hub/`. Set `HF_HOME` and `LLAMA_SWAP_CACHE_DIR` explicitly so you don't accidentally download duplicate 15 GB GGUFs.
5. **Docker Desktop cannot use Metal:** Always run Unsloth Studio (or native `llama-swap`) directly on macOS host (`127.0.0.1:8888` / `:8080`). Keep containers talking to `host.docker.internal:8888/v1`.
6. **Watch `CIANFHOGHLAIM_STRICT_EMBEDDER`:** If `google/embeddinggemma-2` weights aren't cached yet, `cocoindex_flows/_shared/embedder.py` silently falls back to `BAAI/bge-m3` (1024-d, cached at 4.3 GB), then HTTP LiteLLM, then a deterministic hash embedder. Set `CIANFHOGHLAIM_STRICT_EMBEDDER=1` during production CocoIndex runs so you catch missing weights instead of mixing vector spaces.
