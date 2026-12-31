# `meaisinfhoghlaim/` — Multimodal VLM/OCR Ensemble, `MODEL_REGISTRY`, Alignment & Federated QLoRA

> **Domain-transferable document intelligence, 4-path VLM + Classical OCR consensus, 99-entry `MODEL_REGISTRY`, Irish-English & Seanchló alignment, 7-stage QR/PDF certificate generation, and `Unsloth` + `Modal` + `Flower` training across `cianfhoghlaim` and `sruth/*`.**

![Meaisinfhoghlaim 4-Path VLM/OCR Ensemble and Federated QLoRA](../docs/assets/architecture/meaisinfhoghlaim-4path-vlm-ocr-ensemble.svg)

| Visual STEM & Handwritten Diagram Challenge | Multimodal Graph & Vector Grounding (`Cognee` + `LanceDB`) |
| :---: | :---: |
| ![Hand-Painted Law of Cosines Pedagogical Worksheet](../cian_mac_an_déisigh_uí_liatháin/teaching/school_placement/lesson_plans/painted_law_of_cosines_1.png) | ![Cognee Knowledge Graph RAG Pipeline](../docs/research/lance/cognee-RAG/image-1.png) |

---

## 1. Why Meaisínfhoghlaim's Software Stack & Pipeline Combination Works (4 Axes)

| Axis | Key Third-Party Packages Combined | Compounding Architectural Benefit |
|:--|:--|:--|
| **1. Data Engineering & Document AI** | **`PyMuPDF` / `PyMuPDF4LLM`** + **`Docling` (`docling-serve :5001`)** + **`PaddleOCR` / `Dots-OCR` / `Unstract` (`:8000`)** + **`olmOCR-2`** + **`Pydantic v2`** (`schemas_src/`) + **`RAGAS`** (`biep_extraction_consensus`) | Single-engine OCR fails on bilingual `en`/`ga` exam papers, chemical equations, and Seanchló `ponc séimhithe` manuscripts. Fanning complex pages across **4 complementary tracks** (structural table layout, bounding-box OCR, cloud Gemini 4 Neon, and local Gemma 4 Vision) and voting via `RAGAS` eliminates silent column drops and hallucinated diacritics before rows land in **DuckLake `1.5.5`**. |
| **2. Web, Mobile & Client Inference** | **`@huggingface/transformers 4.4` (WebGPU)** + **`Zod v4`** (`@cianfhoghlaim/contracts`) + **Self-Hosted `Convex`** + **`PyMuPDF` / `Pillow` (7-Stage Certificates)** + **`FIBO` 2D Diagrams** | Python `StructuredModel` definitions compile straight into TypeScript `Zod v4` + `Convex` schemas; `/ipad-exams` separates Apple Pencil vector strokes from blank exam PDFs; `certificate/pipeline.py` emits verifiable 1-page QR/PDF awards synced live to `TanStack Start 1.0`. |
| **3. Infra & 6-Plane Compute Split** | **`Unsloth Studio` (`llama-server :8888` on M4 Max Metal)** + **`LiteLLM` (`:4000`)** + **`Modal` (`L4`/`A100`/`H100`)** + **`PlanetScale PS-5` Postgres** + **`rclone` (`20 TB` Drive)** + **`Locket v0.4.0`** | Decouples always-on `arm1-oci` orchestration from burst GPU compute: public (`Zone-A`) OCR shards lease lock-free via `FOR UPDATE SKIP LOCKED` on `Modal` or `Google Colab`, while private (`Zone-B`) legal, policing, and student handwriting runs **100% locally on M4 Max Metal (`:8888`)** with `ZeroEgressViolationError` hard-blocking cloud egress. |
| **4. Dev Stack, Alignment & Training** | **`google-genai` 3.x** + **`HF Transformers` (`llguidance`)** + **`Unsloth` (`FastVisionModel` 4-bit QLoRA)** + **`Flower` (`flwr.dev` `FedAvg`)** + **`VecAlign` / `HunAlign` / `ColPali`** + **`MLflow 3.18` / `Langfuse v4`** | `MODEL_REGISTRY` (`99` entries, `7` families) eliminates hardcoded model strings; `Unsloth` cuts QLoRA VRAM by `70%` (`bf16=True`); `Flower` aggregates LoRA weight deltas without exporting raw private scripts; `MLflow` registers pickle-free `models:/` artifacts alongside `Langfuse` multimodal traces. |

---

## 2. 3-Tier `MODEL_REGISTRY` & 4-Path Consensus Flow

```mermaid
flowchart LR
    PDF["Input PDF / Scan<br/>16 DocumentSource Variants"] --> FAC["LazyPDFFactory<br/>(pdf_factory.py)"]
    FAC --> P1["Track A1: Docling-Serve :5001<br/>Grid & Table Markdown"]
    FAC --> P2["Track A2: PaddleOCR + Dots-OCR<br/>+ Unstract (:8000) BBoxes"]
    FAC --> P3["Track B1 (Zone-A Only):<br/>Gemini 4 Neon / Vertex AI"]
    FAC --> P4["Track B2 (Zone-A & Zone-B):<br/>Local Unsloth Gemma 4 :8888"]

    P1 & P2 & P3 & P4 --> EXT["@structured_extractor<br/>Pydantic v2 + llguidance"]
    EXT --> CONS["RAGAS Consensus Voter<br/>+ Gaelic Fada CER/WER"]
    CONS --> SINK["DuckLake 1.5.5 + CocoIndex 1.4<br/>(EmbeddingGemma-2 768-d -> LanceDB)"]
```

---

## 3. Sub-Package Map

| Directory | Key Modules & Third-Party Integrations |
|:--|:--|
| `models/` | `model_registry.py` (`99` entries across LLM, VLM, OCR, Embedding `google/embeddinggemma-2`, Reranker, Image-Gen, Voice/TTS; re-exported as `cianfhoghlaim.model_registry`) + `registry.py` (`32` `VISION_MODELS`, `6` `CLASSICAL_OCR`) |
| `document_factory/` | `base.py` (`16` `DocumentSource` enums spanning `NCCA`, `SEC`, `CCEA`, `STATUTE`, `COURT_JUDGMENT`, `POLICE_OSINT`, `CYBER_ADVISORY`, `ACADEMIC_ARCHIVE`), `pdf_factory.py`, and `ipad_exam_bridge.py` |
| `ocr/` & `backends/` | `ensembled_extractor.py` (4-path concurrent fan-out), `OCRAdapterRegistry` (`Docling`, `PaddleOCR`, `Dots-OCR`, `Tesseract`, `Unstract`), and Irish fada/lenition CER scorers |
| `alignment/` | `IrishEnglishAligner` (`VecAlign`, `HunAlign`, `GaoisAlign`, `Hybrid`), `ColPaliAligner` visual-patch retrieval, G2P phonology, and `Canúint` dialect classifiers |
| `certificate/` | `pipeline.py` — 7-stage bilingual EN/GA certificate generator (`Pillow` PNG + `PyMuPDF` 1-page PDF + `Convex` sync + `RunLineageRecorder`) |
| `training/` & `federated/` | Local `Unsloth` `FastVisionModel` 4-bit QLoRA (`M4 Max`), headless `Modal` GPU burst jobs (`modal_finetune/`), and `Flower` federated LoRA-delta aggregation |
| `media_studio/` & `evaluation/` | `FIBO` 2D syllabus apparatus diagrams, description-only `media-intel` (`shippable=false`), and `RAGAS` + `MLflow 3.18` OCR benchmark harnesses (paired with [`../notebooks/colab/`](../notebooks/colab/README.md) `07` & `08`) |

---

## 4. Quick Verification Commands

```bash
# Audit all 99 MODEL_REGISTRY entries & 3-tier fallback chains
uv run python -c "from cianfhoghlaim.model_registry import MODEL_REGISTRY, GOOGLE_AI_ULTRA_MODELS, FALLBACK_CHAIN_TEXT_LLM; print(len(MODEL_REGISTRY), GOOGLE_AI_ULTRA_MODELS)"
mise run ml:registry:audit

# Inspect all 16 transferable DocumentSource types & M4 Max optimal OCR selector
uv run python -c "from meaisinfhoghlaim.document_factory.base import DocumentSource; from meaisinfhoghlaim.models.registry import select_optimal_for_m4_max; print([s.value for s in DocumentSource], select_optimal_for_m4_max())"

# Run certificate pipeline & schema extraction checks
uv run pytest tests/test_phase7_certificate_pipeline.py -v
```

**Related READMEs:** [`../schemas_src/README.md`](../schemas_src/README.md) · [`../packages/structured-output/README.md`](../packages/structured-output/README.md) · [`../notebooks/colab/README.md`](../notebooks/colab/README.md) · [`../docs/MODELS-SCHEMAS-AND-OCR.md`](../docs/MODELS-SCHEMAS-AND-OCR.md)
