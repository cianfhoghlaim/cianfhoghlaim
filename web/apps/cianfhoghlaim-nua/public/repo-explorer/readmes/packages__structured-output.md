# `packages/structured-output/` (`cianfhoghlaim-structured-output`)

> **Pure-Python `Pydantic v2` + `google-genai` + `Hugging Face Transformers` (`llguidance` / `outlines-core`) structured extraction runtime powering `schemas_src/` across `cianfhoghlaim` and all 6 `sruth/*` verticals.**

Back to workspace packages index: [`../README.md`](../README.md) · Schema registry: [`../../schemas_src/README.md`](../../schemas_src/README.md).

## Key Third-Party Package Synergy

| Module | Third-Party Packages Combined | Why It Matters |
|:--|:--|:--|
| `base.py` & `dynamic_schema.py` | **`pydantic>=2.10`** (`create_model`, JSON Schema `2020-12`) | Zero custom DSL compilation step; builds runtime strand/rubric schemas dynamically from syllabus metadata. |
| `registry_and_runner.py` | **`google-genai` 3.x** (`response_json_schema`) + **`openai`** (`strict: true` for `:8888` `llama-server` / `LiteLLM`) | Seamless 3-tier failover (**Gemini 4 → Vertex AI → Local Unsloth Gemma 4 `:8888`**) with hard `ZeroEgressViolationError` blocking cloud calls on `stedding/` paths. |
| `hf_response_parser.py` | **`transformers>=5.24`** + **`llguidance` / `outlines-core`** | Separates `<thought>` reasoning blocks (`enable_thinking=True`) from token-level grammar-constrained JSON output on local Apple Silicon / Colab GPUs, matching browser `@huggingface/transformers@4.4.0` WebGPU workers. |
| `collector.py` | **`Pydantic Logfire`** + **`Langfuse v4`** | Captures token counts, latency, model tier, and reasoning traces per extraction call. |

```bash
uv run pytest packages/structured-output/ -v
uv run python -m schemas_src.cli check
```
