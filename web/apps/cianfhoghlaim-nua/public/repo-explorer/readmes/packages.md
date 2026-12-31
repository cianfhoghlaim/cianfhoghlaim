# `packages/` — Shared Python Workspace Packages

> **Shared `cianfhoghlaim.*` substrate consumed across the root Education platform and isolated `sruth/*` verticals.**

Managed via `uv` workspaces in the root [`pyproject.toml`](../pyproject.toml) (`[tool.uv.workspace] members = ["packages/*"]`), these ten namespace packages (`version = "0.4.0"`, `requires-python = ">=3.13,<3.15"`) enforce the monorepo isolation rule: **`sruth/<flow_A>/` never imports from `sruth/<flow_B>/`**—shared primitives live here instead.

---

## Package Inventory

| Workspace Package | Import Namespace | Key Exports & Purpose | Definition |
|:--|:--|:--|:--|
| `cianfhoghlaim-model-registry` | `cianfhoghlaim.model_registry` | Re-exports `MODEL_REGISTRY`, `VISION_MODELS`, `CLASSICAL_OCR`, `TEXT_MODELS`, `GOOGLE_AI_ULTRA_MODELS`, `FALLBACK_CHAIN_TEXT_LLM`, `FALLBACK_CHAIN_VISION_LLM`, `EMBEDDING_GEMMA_2_SPEC`, `TEANGA_VERNACULAR_MODELS`, `filter_models`, and `model_for` from `meaisinfhoghlaim.models.model_registry`. Canonical 3-tier Gemini → Vertex AI → Unsloth Studio Gemma 4 routing plus `google/embeddinggemma-2` (`768-d` `bfloat16`) / `BAAI/bge-m3`. | [`model-registry/pyproject.toml`](model-registry/pyproject.toml) |
| `cianfhoghlaim-dlt-common` | `cianfhoghlaim.dlt_common` | Shared `dlt` 1.33+ destination factories (`get_duckdb_destination`, `get_motherduck_destination`, `get_filesystem_destination`, `get_iceberg_destination`), DuckLake + Lance Namespace federation (`attach_ducklake`, `attach_lance_namespace`, `connect_lance_namespace`, `lakehouse_connection`), Parquet manifest access (`read_manifest_rows`, `STANDARD_BI_SCHEMA_CONTRACT`), and cache-first HTTP helpers (`build_http_client`, `use_local_scrapes`, `local_ingest_cache_dir`). | [`dlt-common/pyproject.toml`](dlt-common/pyproject.toml) |
| `cianfhoghlaim-agui-bridge` | `cianfhoghlaim.agui_bridge` | Shared AG-UI 1.0 streaming bridge: all 17 `AGUIEventType` variants + `GENERATIVE_UI` (`protocol.py`), `EventTranslator` / `AgentEvent` (`event_translator.py`), `SessionManager` / `Session` (`session_manager.py`), and FastAPI SSE streaming models (`AGUIMessage`, `AGUIRequest` in `streaming.py`). | [`agui-bridge/pyproject.toml`](agui-bridge/pyproject.toml) |
| `cianfhoghlaim-observability` | `cianfhoghlaim.observability` | Bridge package extending `__path__` to root [`observability/`](../observability/README.md) (`init_observability`, `init_all_observability`, `get_tracer`, `get_langfuse_client`, `get_logger`) plus `env_config` (`ENV_VAR_MATRIX`, `LITELLM_URL`, `LANGFUSE_URL`, `MLFLOW_URL`, `FALKORDB_URL`, `LANCEDB_URL`, `LOGFIRE_TOKEN`, `resolve_cognee_backend_with_fallback`). | [`observability/pyproject.toml`](observability/pyproject.toml) |
| `cianfhoghlaim-theming` | `cianfhoghlaim.theming` | British Isles 8-subnation & awarding-body palette registry (`JURISDICTIONS`, `BOARDS`, `SAFEGUARDING_BODIES`, `CANONICAL_SUBNATION_SLUGS`, `list_theme_names`, `load_theme` over `themes/*.json`) and CIE-Lab perceptual color math (`hex_to_rgb`, `rgb_to_lab`, `delta_e`, `is_valid_hex`, `DELTA_E_JND`, `DELTA_E_PERCEPTIBLE`). | [`theming/pyproject.toml`](theming/pyproject.toml) |
| `cianfhoghlaim-codeolas` | `cianfhoghlaim.codeolas` | Códeolas source tracker: `load_catalog`, `Source`/`Snapshot`/`Change`, 5 fetchers (`github_repo`, `docs_site`, `wikipedia_page` + clipping freshness, `local_path`, `media_dir`), dlt → DuckDB `codeolas.{sources,snapshots,changes}`, CLI `codeolas validate\|list\|sync\|report\|diff`. | [`codeolas/pyproject.toml`](codeolas/pyproject.toml) |
| `cianfhoghlaim-fleet` | `cianfhoghlaim.fleet` | `MODEL_REGISTRY`-backed `TuathaConfig`, 5 Google ADK `2.16+` educational agents (`ocr_router_agent`, `htr_fine_tuner_agent`, `schema_extractor_agent`, `eval_orchestrator_agent`, `alignment_worker_agent`), and OCR/VLM/HTR tools (`ocr_gemma4_26b`, `ocr_gemma4_e4b`, `ocr_docling`, `ocr_unstract`, `bilingual_align`, `eval_orchestrator`, `htr_finetune_unsloth_local`). | [`fleet/pyproject.toml`](fleet/pyproject.toml) |
| `cianfhoghlaim-oss-browser` | `cianfhoghlaim.oss_browser` | 100% self-hosted open-source browser & scraping router (`OssBrowserRouter`, `FirecrawlCompatClient`: Crawl4AI `v0.9.x` REST/MCP → Playwright CDP → ChangeDetection.io → cache-first `httpx`). | [`oss-browser/pyproject.toml`](oss-browser/pyproject.toml) |
| `cianfhoghlaim-civic-resolver` | `cianfhoghlaim.civic_resolver` | Cache-first sync + async civic & official-media-fediverse resolver (Mastodon WebFinger, Bluesky ATProto XRPC, Wikipedia `en`/`ga`/`cy`/`gd`, UK Companies House + Irish CRO). | [`civic-resolver/pyproject.toml`](civic-resolver/pyproject.toml) |
| `cianfhoghlaim-web3-credentials` | `cianfhoghlaim.web3_credentials` | Shared Tier-1 cryptographic & smart-contract substrate: pure-Python Ethereum `Keccak-256`, OpenZeppelin sorted-pair Merkle trees, Soulbound credential ABIs (`AchievementToken`, `CredAnchor`, `RevocationList`), $GF(2^{521}-1)$ Shamir threshold secret sharing, GCHQ/NCSC-aligned Hybrid Classical+PQC (`X25519+ML-KEM-768` & `Ed25519+ML-DSA-65`), 3-primitive semantic coordination proofs, and `Foundry` (`forge test`) runner. | [`web3-credentials/pyproject.toml`](web3-credentials/pyproject.toml) |
| `cianfhoghlaim-structured-output` | `cianfhoghlaim.structured_output` | Pure `Pydantic v2` + `google-genai` `response_json_schema` + `HF Transformers` (`llguidance` / `outlines-core`) 3-tier `@structured_extractor` runtime (`DynamicSchemaBuilder`, thinking-aware parser, `ZeroEgressViolationError` guard). | [`structured-output/README.md`](structured-output/README.md) |

---

## Layout

```text
packages/
├── agui-bridge/src/cianfhoghlaim/agui_bridge/      # AG-UI 1.0 protocol, translator, sessions, SSE streaming
├── civic-resolver/src/cianfhoghlaim/civic_resolver/# Civic, Fediverse, Wikipedia & corporate registry resolver
├── codeolas/src/cianfhoghlaim/codeolas/            # Códeolas source catalog (catalog/*.yaml) + change tracker
├── dlt-common/src/cianfhoghlaim/dlt_common/        # dlt destinations, DuckLake/LanceDB attach, cache-first HTTP
├── fleet/src/cianfhoghlaim/fleet/                  # TuathaConfig, ADK educational agents, Gemma 4 / Docling tools
├── model-registry/src/cianfhoghlaim/model_registry/# Bridge re-export of meaisinfhoghlaim.models.model_registry
├── observability/src/cianfhoghlaim/observability/  # Root observability bridge + CIANFHOGHLAIM_* env_config
├── oss-browser/src/cianfhoghlaim/oss_browser/      # Self-hosted Crawl4AI v0.9.x / Playwright CDP browser router
├── theming/src/cianfhoghlaim/theming/              # Jurisdictional palettes (themes/*.json) + CIE-Lab color math
└── web3-credentials/src/cianfhoghlaim/web3_credentials/ # Soulbound credential hashing & off-chain Merkle verification
```

---

## Usage & Verification

Install all workspace members in editable mode via `uv sync` (configured in [`pyproject.toml`](../pyproject.toml) under `[tool.uv.sources]`), then verify imports:

```bash
uv run python -c "
from cianfhoghlaim.model_registry import MODEL_REGISTRY, GOOGLE_AI_ULTRA_MODELS
from cianfhoghlaim.dlt_common import use_local_scrapes, get_duckdb_destination
from cianfhoghlaim.agui_bridge import AGUIEventType
from cianfhoghlaim.observability import env_config
from cianfhoghlaim.theming import list_theme_names
from cianfhoghlaim.fleet.config import TuathaConfig
print('models:', len(GOOGLE_AI_ULTRA_MODELS), 'themes:', len(list_theme_names()), 'litellm:', env_config.LITELLM_URL)
"
mise run ml:registry:audit
mise run core:validate-env
```

---

## Related Docs

- [Root `README.md`](../README.md) · [Documentation Hub](../docs/README.md)
- [`meaisinfhoghlaim/README.md`](../meaisinfhoghlaim/README.md) · [`dlt_sources/README.md`](../dlt_sources/README.md) · [`agents/README.md`](../agents/README.md)
- [`docs/MONOREPO-AND-SRUTH.md`](../docs/MONOREPO-AND-SRUTH.md) · [`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`](../docs/ANTIGRAVITY-AND-ECOSYSTEM.md)
