# `schemas_src/` — Canonical Pydantic v2 Schema & `@structured_extractor` Registry

> **Single source of truth (`900` `StructuredModel` classes, `451` `StrEnum` enums, `556` `@structured_extractor` callables) driving Python LLM extraction, DuckLake table contracts, TypeScript `Zod v4` schemas, and Self-Hosted `Convex` validators — with zero external DSL compilers.**

![Schema-Driven Extraction Pipeline](../docs/assets/architecture/meaisinfhoghlaim-4path-vlm-ocr-ensemble.svg)

---

## 1. Cross-Stack Codegen & Runtime Synergy

```mermaid
flowchart LR
    PY["schemas_src/types.py<br/>900 Pydantic v2 Models<br/>+ 556 @structured_extractor"] --> GENAI["Tier 1/2: google-genai<br/>response_json_schema"]
    PY --> HFL["Tier 3: HF Transformers<br/>llguidance + Unsloth :8888"]
    PY --> CODEGEN["schemas_src.cli codegen<br/>JSON Schema 2020-12"]
    CODEGEN --> ZOD["@cianfhoghlaim/contracts<br/>TypeScript Zod v4 + oRPC"]
    CODEGEN --> CVX["@cianfhoghlaim/db<br/>Self-Hosted Convex Tables"]
    CODEGEN --> WEBGPU["Browser Transformers.js 4.4<br/>WebGPU Worker Extraction"]
```

- **Zero External DSL Lock-In:** Standard **Pydantic v2** (`StructuredModel`, `DynamicSchemaBuilder` via `pydantic.create_model`) replaces external schema compilers while preserving thinking-token separation and strict constrained decoding.
- **3-Tier Client Binding (`_shared/clients.py`):** Every `@structured_extractor` resolves dynamically through `MODEL_REGISTRY` (**Gemini 4 Carbon/Neon/Hydrogen → Vertex AI → Local Unsloth Gemma 4 `:8888`**), locking `Zone-B` vaults exclusively to `:8888`.

---

## 2. Layout & CLI

| Path | Contents |
|:--|:--|
| `types.py` | **900** `StructuredModel` domain models + **451** `StrEnum` taxonomies |
| `extractors/` | **556** `@structured_extractor` functions across `british_isles/`, `ciancheiltis/`, `processing/`, `tuatha/`, `sruth/`, and `_shared/` |
| `_shared/` | `clients.py` (3-tier `StructuredClientRegistry`), `dltq_naming.py` (canonical DuckLake table/column naming) |
| `cli.py` | Validation, linting, drift checks, and TypeScript/Convex codegen (`uv run python -m schemas_src.cli check`) |

```bash
uv run python -m schemas_src.cli check     # Validate all 900 models, 556 extractors & 3-tier clients
uv run python -m schemas_src.cli status    # Print domain counts & codegen parity report
```

See [`../packages/structured-output/README.md`](../packages/structured-output/README.md) and [`../meaisinfhoghlaim/README.md`](../meaisinfhoghlaim/README.md).
