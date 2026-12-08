"""Generate bonneagar/stacks/litellm/config/config.yaml from MODEL_REGISTRY.

Canonical 3-tier Google AI Ultra -> Vertex AI -> Unsloth Studio Gemma 4 routing:
  1. Google AI Ultra / AI Studio (`gemini-4-carbon-aistudio`, `gemini-4-neon-aistudio`,
     `gemini-3.5-flash-aistudio`, `gemini-3.5-flash`, `gemini-3.5-flash-lite`,
     `gemini-2.5-pro`, `gemini-2.5-flash`, `gemini-embedding-2-preview`)
  2. Vertex AI (`vertex/gemini-3.5-flash`, `vertex/gemini-2.5-pro`, `vertex/gemini-2.5-flash`)
  3. Local Unsloth Studio Gemma 4 on Apple Metal GPU (`${UNSLOTH_BASE_URL:-http://host.docker.internal:8888/v1}`):
     `gemma-4-26b-a4b`, `gemma-4-12b`, `gemma-4-e4b`, `gemma-4-e2b`,
     `local/unsloth/gemma-4-*`, `local/vision/gemma-4-*`,
     `local/ocr/gemma-4-26B-A4B-vision`, `embeddinggemma-300m`
  4. Active Specialist OCR & Irish models (`molmo2-*`, `olmocr-2-7b-1025`,
     `granite-docling-258M`, `dots-ocr`, `paddleocr-vl-1.6`, `uccix-*`)

Usage:
    uv run python scripts/generate_litellm_config.py --write
    uv run python scripts/generate_litellm_config.py > bonneagar/stacks/litellm/config/config.yaml
"""

from __future__ import annotations

import argparse
import os
import sys
import warnings
from io import StringIO
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

warnings.filterwarnings("ignore")

from meaisinfhoghlaim.models import MODEL_REGISTRY  # noqa: E402
from meaisinfhoghlaim.models.registry import ModelBackend, VISION_MODELS  # noqa: E402

DEFAULT_CONFIG_PATH = _REPO_ROOT / "bonneagar" / "stacks" / "litellm" / "config" / "config.yaml"
UNSLOTH_API_BASE = "${UNSLOTH_BASE_URL:-http://host.docker.internal:8888/v1}"

BACKEND_URLS = {
    ModelBackend.UNSLOTH: UNSLOTH_API_BASE,
    ModelBackend.LLAMASWAP: "http://llama-swap:8080/v1",
    ModelBackend.MLX: "http://mlx-omni:10240/v1",
    ModelBackend.TRANSFORMERS: "http://transformers:5000/v1",
    ModelBackend.DOCLING: "http://docling-serve:5001/v1",
}


def render_header() -> str:
    return """# =============================================================================
# LITELLM GATEWAY CONFIG — Cianfhoghlaim (Google AI Ultra -> Vertex -> Gemma 4)
# =============================================================================
# Deterministically generated from `cianfhoghlaim.model_registry.MODEL_REGISTRY`.
#
# Canonical 3-tier chain:
#   Tier 1: Google AI Ultra / AI Studio (`gemini-4-carbon-aistudio`, `gemini-4-neon-aistudio`, `gemini-3.5-flash-aistudio`)
#   Tier 2: Vertex AI Gemini (`vertex/gemini-3.5-flash`, `vertex/gemini-2.5-pro`)
#   Tier 3: Native macOS Unsloth Studio Gemma 4 Metal GPU (`${UNSLOTH_BASE_URL:-http://host.docker.internal:8888/v1}`)
#
# Regenerate: uv run python scripts/generate_litellm_config.py --write
# Validate:   uv run python scripts/validate_litellm_config.py
# =============================================================================

model_list:

"""


def render_cloud_tiers() -> str:
    return """  # ===========================================================================
  # TIER 1: GOOGLE AI ULTRA & AI STUDIO (GEMINI_API_KEY)
  # ===========================================================================

  - model_name: gemini-4-carbon-aistudio
    litellm_params:
      model: gemini/gemini-2.5-pro
      api_key: os.environ/GEMINI_API_KEY
      timeout: 600
    model_info:
      description: "Google AI Ultra Tier 1 Strong / Reasoning / Long-Context (Gemini 4 Carbon)"
      capabilities: ["chat", "reasoning", "function_calling", "json_mode", "long_context"]
      tier: ultra

  - model_name: gemini-4-neon-aistudio
    litellm_params:
      model: gemini/gemini-3.5-flash
      api_key: os.environ/GEMINI_API_KEY
      timeout: 600
    model_info:
      description: "Google AI Ultra Tier 1 Multimodal & Agentic Workhorse (Gemini 4 Neon)"
      capabilities: ["chat", "vision", "multimodal", "function_calling", "json_mode", "long_context"]
      tier: ultra

  - model_name: gemini-3.5-flash-aistudio
    litellm_params:
      model: gemini/gemini-3.5-flash
      api_key: os.environ/GEMINI_API_KEY
      timeout: 300
    model_info:
      description: "Canonical Tier 1 Primary across Cianfhoghlaim and all sruth/* flows"
      capabilities: ["chat", "function_calling", "json_mode", "long_context"]
      tier: ultra

  - model_name: gemini-3.5-flash
    litellm_params:
      model: gemini/gemini-3.5-flash
      api_key: os.environ/GEMINI_API_KEY
      timeout: 300
    model_info:
      description: "Gemini 3.5 Flash primary route"
      capabilities: ["chat", "function_calling", "json_mode", "long_context"]
      tier: ultra

  - model_name: gemini-3.5-flash-lite
    litellm_params:
      model: gemini/gemini-3.5-flash-lite
      api_key: os.environ/GEMINI_API_KEY
      timeout: 180
    model_info:
      description: "Gemini 3.5 Flash-Lite / Gemini 4 Flash-Lite high-throughput fast tier"
      capabilities: ["chat", "json_mode"]
      tier: ultra

  - model_name: gemini-2.5-pro
    litellm_params:
      model: gemini/gemini-2.5-pro
      api_key: os.environ/GEMINI_API_KEY
      timeout: 600
    model_info:
      description: "Gemini 2.5 Pro strong hosted compatibility route"
      capabilities: ["chat", "reasoning", "function_calling", "json_mode"]
      tier: ultra

  - model_name: gemini-2.5-flash
    litellm_params:
      model: gemini/gemini-2.5-flash
      api_key: os.environ/GEMINI_API_KEY
      timeout: 300
    model_info:
      description: "Gemini 2.5 Flash ADK compatibility route"
      capabilities: ["chat", "function_calling", "json_mode"]
      tier: ultra

  - model_name: gemini-embedding-2-preview
    litellm_params:
      model: gemini/gemini-embedding-2-preview
      api_key: os.environ/GEMINI_API_KEY
      timeout: 180
    model_info:
      description: "Google AI Ultra Gemini Embedding 2 Preview"
      capabilities: ["embedding"]
      tier: ultra

  # ===========================================================================
  # TIER 2: GOOGLE CLOUD VERTEX AI FALLBACK (GOOGLE_CLOUD_PROJECT + ADC)
  # ===========================================================================

  - model_name: vertex/gemini-3.5-flash
    litellm_params:
      model: vertex_ai/gemini-3.5-flash
      vertex_project: os.environ/GOOGLE_CLOUD_PROJECT
      vertex_location: os.environ/GOOGLE_CLOUD_LOCATION
      timeout: 300
    model_info:
      description: "Vertex AI Gemini 3.5 Flash (Tier 2 enterprise cloud fallback)"
      capabilities: ["chat", "function_calling", "json_mode", "long_context"]
      tier: vertex

  - model_name: vertex/gemini-2.5-pro
    litellm_params:
      model: vertex_ai/gemini-2.5-pro
      vertex_project: os.environ/GOOGLE_CLOUD_PROJECT
      vertex_location: os.environ/GOOGLE_CLOUD_LOCATION
      timeout: 600
    model_info:
      description: "Vertex AI Gemini 2.5 Pro (Tier 2 strong cloud fallback)"
      capabilities: ["chat", "reasoning", "function_calling", "json_mode"]
      tier: vertex

  - model_name: vertex/gemini-2.5-flash
    litellm_params:
      model: vertex_ai/gemini-2.5-flash
      vertex_project: os.environ/GOOGLE_CLOUD_PROJECT
      vertex_location: os.environ/GOOGLE_CLOUD_LOCATION
      timeout: 300
    model_info:
      description: "Vertex AI Gemini 2.5 Flash (Tier 2 fast cloud fallback)"
      capabilities: ["chat", "function_calling", "json_mode"]
      tier: vertex

"""


def render_unsloth_gemma4() -> str:
    return f"""  # ===========================================================================
  # TIER 3: LOCAL UNSLOTH STUDIO GEMMA 4 (NATIVE MACOS METAL GPU :8888/v1)
  # ===========================================================================

  - model_name: gemma-4-26b-a4b
    litellm_params:
      model: openai/unsloth/gemma-4-26B-A4B-it-GGUF
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 900
    model_info:
      description: "Gemma 4 26B-A4B MoE UD-Q4_K_XL via Unsloth Studio Metal GPU (Tier 3 primary)"
      capabilities: ["chat", "vision", "function_calling", "gaelic", "multilingual"]
      unsloth_id: "unsloth/gemma-4-26B-A4B-it-GGUF"
      upstream_id: "google/gemma-4-26B-A4B-it"
      tier: local

  - model_name: gemma-4-12b
    litellm_params:
      model: openai/unsloth/gemma-4-12B-it-GGUF
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 600
    model_info:
      description: "Gemma 4 12B Unified UD-Q4_K_XL via Unsloth Studio Metal GPU"
      capabilities: ["chat", "vision", "function_calling", "gaelic", "multilingual"]
      unsloth_id: "unsloth/gemma-4-12B-it-GGUF"
      upstream_id: "google/gemma-4-12B-it"
      tier: local

  - model_name: gemma-4-e4b
    litellm_params:
      model: openai/unsloth/gemma-4-E4B-it-GGUF
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 600
    model_info:
      description: "Gemma 4 E4B UD-Q4_K_XL via Unsloth Studio Metal GPU (Tier 3 light)"
      capabilities: ["chat", "vision", "gaelic", "multilingual"]
      unsloth_id: "unsloth/gemma-4-E4B-it-GGUF"
      upstream_id: "google/gemma-4-E4B-it"
      tier: local

  - model_name: gemma-4-e2b
    litellm_params:
      model: openai/unsloth/gemma-4-E2B-it-GGUF
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 300
    model_info:
      description: "Gemma 4 E2B UD-Q4_K_XL via Unsloth Studio Metal GPU (Tier 3 edge)"
      capabilities: ["chat", "vision", "gaelic", "multilingual"]
      unsloth_id: "unsloth/gemma-4-E2B-it-GGUF"
      upstream_id: "google/gemma-4-E2B-it"
      tier: local

  - model_name: local/unsloth/gemma-4-26b-a4b
    litellm_params:
      model: openai/unsloth/gemma-4-26B-A4B-it-GGUF
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 900
    model_info:
      description: "Namespaced Unsloth Studio Gemma 4 26B-A4B route"
      capabilities: ["chat", "vision", "function_calling"]
      unsloth_id: "unsloth/gemma-4-26B-A4B-it-GGUF"
      tier: local

  - model_name: local/unsloth/gemma-4-12b
    litellm_params:
      model: openai/unsloth/gemma-4-12B-it-GGUF
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 600
    model_info:
      description: "Namespaced Unsloth Studio Gemma 4 12B route"
      capabilities: ["chat", "vision"]
      unsloth_id: "unsloth/gemma-4-12B-it-GGUF"
      tier: local

  - model_name: local/unsloth/gemma-4-e4b
    litellm_params:
      model: openai/unsloth/gemma-4-E4B-it-GGUF
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 600
    model_info:
      description: "Namespaced Unsloth Studio Gemma 4 E4B route"
      capabilities: ["chat", "vision"]
      unsloth_id: "unsloth/gemma-4-E4B-it-GGUF"
      tier: local

  - model_name: local/unsloth/gemma-4-e2b
    litellm_params:
      model: openai/unsloth/gemma-4-E2B-it-GGUF
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 300
    model_info:
      description: "Namespaced Unsloth Studio Gemma 4 E2B route"
      capabilities: ["chat", "vision"]
      unsloth_id: "unsloth/gemma-4-E2B-it-GGUF"
      tier: local

  - model_name: local/ocr/gemma-4-26B-A4B-vision
    litellm_params:
      model: openai/unsloth/gemma-4-26B-A4B-it-GGUF
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 1200
    model_info:
      description: "Canonical BAML OCR/VLM route (LlamaSwapGemma4Vision / BIEPV3Vision / ComicScholarship)"
      capabilities: ["ocr", "vision", "vlm", "tables", "diagram", "gaelic"]
      unsloth_id: "unsloth/gemma-4-26B-A4B-it-GGUF"
      upstream_id: "google/gemma-4-26B-A4B-it"
      tier: local

  - model_name: embeddinggemma-300m
    litellm_params:
      model: openai/unsloth/EmbeddingGemma-300M
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 300
    model_info:
      description: "EmbeddingGemma 300M local embedder via Unsloth Studio"
      capabilities: ["embedding"]
      unsloth_id: "unsloth/EmbeddingGemma-300M"
      upstream_id: "google/embeddinggemma-300m"
      tier: local

  - model_name: local/unsloth/embeddinggemma-300m
    litellm_params:
      model: openai/unsloth/EmbeddingGemma-300M
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 300
    model_info:
      description: "Namespaced EmbeddingGemma 300M route via Unsloth Studio"
      capabilities: ["embedding"]
      unsloth_id: "unsloth/EmbeddingGemma-300M"
      tier: local

  - model_name: local/unsloth/diffusiongemma-26b-a4b
    litellm_params:
      model: openai/unsloth/diffusiongemma-26B-A4B-it-GGUF
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 600
    model_info:
      description: "DiffusionGemma 26B-A4B MoE image generation via Unsloth Studio"
      capabilities: ["image_gen"]
      unsloth_id: "unsloth/diffusiongemma-26B-A4B-it-GGUF"
      tier: local

"""


def render_specialist_ocr_and_irish() -> str:
    """Render active (`available=True`) VISION_MODELS & Irish text routes."""
    out = StringIO()
    out.write("  # ===========================================================================\n")
    out.write("  # LOCAL VISION, OCR SPECIALISTS & IRISH LANGUAGE ROUTES\n")
    out.write("  # ===========================================================================\n\n")

    for key in sorted(VISION_MODELS.keys()):
        vmodel = VISION_MODELS[key]
        if not vmodel.available:
            continue
        if vmodel.backend == ModelBackend.UNSTRACT:
            continue
        api_base = BACKEND_URLS.get(vmodel.backend)
        if api_base is None:
            continue

        if vmodel.backend == ModelBackend.UNSLOTH:
            target_id = vmodel.unsloth_id or vmodel.upstream_id or key
            litellm_model = f"openai/{target_id}"
            api_key = "os.environ/UNSLOTH_API_KEY"
        elif vmodel.backend == ModelBackend.LLAMASWAP:
            litellm_model = f"openai/{key}"
            api_key = "not-needed"
        elif vmodel.unsloth_id:
            litellm_model = f"openai/{vmodel.unsloth_id.split('/')[-1]}"
            api_key = "not-needed"
        elif vmodel.upstream_id:
            litellm_model = f"openai/{vmodel.upstream_id.split('/')[-1].split(':')[0]}"
            api_key = "not-needed"
        else:
            litellm_model = f"openai/{key}"
            api_key = "not-needed"

        caps = [c.value for c in vmodel.capabilities]
        desc = (vmodel.notes or key).replace('"', "'")[:110]
        timeout = 1200 if "26B" in key or "26b" in key else 600

        out.write(f"  - model_name: local/vision/{key}\n")
        out.write("    litellm_params:\n")
        out.write(f"      model: {litellm_model}\n")
        out.write(f"      api_base: {api_base}\n")
        out.write(f"      api_key: {api_key}\n")
        out.write(f"      timeout: {timeout}\n")
        out.write("    model_info:\n")
        out.write(f'      description: "{desc}"\n')
        out.write(f"      capabilities: {caps}\n")
        if vmodel.unsloth_id:
            out.write(f'      unsloth_id: "{vmodel.unsloth_id}"\n')
        out.write(f'      upstream_id: "{vmodel.upstream_id}"\n')
        out.write("      tier: local\n\n")

    # Active non-Qwen image_gen & voice routes from MODEL_REGISTRY
    for entry in MODEL_REGISTRY.filter(family="image_gen", available=True):
        if not entry.litellm_alias or entry.litellm_alias == "local/unsloth/diffusiongemma-26b-a4b":
            continue
        target_model = f"openai/{entry.unsloth_id or entry.upstream_id}"
        out.write(f"  - model_name: {entry.key}\n")
        out.write("    litellm_params:\n")
        out.write(f"      model: {target_model}\n")
        out.write(f"      api_base: {UNSLOTH_API_BASE}\n")
        out.write("      api_key: os.environ/UNSLOTH_API_KEY\n")
        out.write("      timeout: 600\n")
        out.write("    model_info:\n")
        out.write(f'      description: "{entry.notes[:100]}"\n')
        out.write('      capabilities: ["image_gen"]\n')
        out.write("      tier: local\n\n")

    return out.getvalue()


def render_aliases() -> str:
    return f"""  # ===========================================================================
  # CANONICAL ROLE ALIASES (Gemini -> Vertex -> Unsloth Gemma 4)
  # ===========================================================================

  - model_name: default
    litellm_params:
      model: gemini/gemini-3.5-flash
      api_key: os.environ/GEMINI_API_KEY
      timeout: 300
    model_info:
      description: "Alias: default -> Gemini 3.5 Flash -> Vertex Gemini -> Unsloth Gemma 4 26B-A4B"
      capabilities: ["chat", "function_calling", "default", "alias"]
      tier: ultra
      fallback_chain: ["gemini-3.5-flash-aistudio", "vertex/gemini-3.5-flash", "gemma-4-26b-a4b", "gemma-4-e4b"]

  - model_name: strong
    litellm_params:
      model: gemini/gemini-2.5-pro
      api_key: os.environ/GEMINI_API_KEY
      timeout: 600
    model_info:
      description: "Alias: strong -> Google AI Ultra Gemini 4 Carbon -> Vertex -> Unsloth Gemma 4 26B-A4B"
      capabilities: ["chat", "reasoning", "long_context", "alias"]
      tier: ultra
      fallback_chain: ["gemini-4-carbon-aistudio", "vertex/gemini-2.5-pro", "gemma-4-26b-a4b"]

  - model_name: fast
    litellm_params:
      model: gemini/gemini-3.5-flash-lite
      api_key: os.environ/GEMINI_API_KEY
      timeout: 180
    model_info:
      description: "Alias: fast -> Gemini 3.5 Flash-Lite -> Vertex -> Unsloth Gemma 4 E4B"
      capabilities: ["chat", "fast", "alias"]
      tier: ultra
      fallback_chain: ["gemini-3.5-flash-lite", "vertex/gemini-3.5-flash", "gemma-4-e4b"]

  - model_name: vision
    litellm_params:
      model: gemini/gemini-3.5-flash
      api_key: os.environ/GEMINI_API_KEY
      timeout: 600
    model_info:
      description: "Alias: vision -> Google AI Ultra Gemini 4 Neon -> Vertex -> Unsloth Gemma 4 26B-A4B Vision"
      capabilities: ["vision", "vlm", "alias"]
      tier: ultra
      fallback_chain: ["gemini-4-neon-aistudio", "vertex/gemini-3.5-flash", "local/ocr/gemma-4-26B-A4B-vision", "gemma-4-e4b"]

  - model_name: ocr
    litellm_params:
      model: gemini/gemini-3.5-flash
      api_key: os.environ/GEMINI_API_KEY
      timeout: 600
    model_info:
      description: "Alias: ocr -> Gemini 3.5 Flash -> Vertex -> Unsloth Gemma 4 26B-A4B Vision -> olmOCR-2"
      capabilities: ["ocr", "vision", "alias"]
      tier: ultra
      fallback_chain: ["gemini-3.5-flash-aistudio", "vertex/gemini-3.5-flash", "local/ocr/gemma-4-26B-A4B-vision", "local/vision/olmocr-2-7b-1025"]

  - model_name: extract
    litellm_params:
      model: gemini/gemini-3.5-flash
      api_key: os.environ/GEMINI_API_KEY
      timeout: 600
    model_info:
      description: "Alias: extract -> Gemini 3.5 Flash -> Vertex -> Unsloth Gemma 4 26B-A4B / 12B"
      capabilities: ["extraction", "json_mode", "alias"]
      tier: ultra
      fallback_chain: ["gemini-3.5-flash-aistudio", "vertex/gemini-3.5-flash", "gemma-4-26b-a4b", "gemma-4-12b"]

  - model_name: math
    litellm_params:
      model: gemini/gemini-2.5-pro
      api_key: os.environ/GEMINI_API_KEY
      timeout: 600
    model_info:
      description: "Alias: math -> Google AI Ultra Gemini 4 Carbon -> Vertex -> Unsloth Gemma 4 26B-A4B"
      capabilities: ["math", "reasoning", "latex", "alias"]
      tier: ultra
      fallback_chain: ["gemini-4-carbon-aistudio", "vertex/gemini-2.5-pro", "gemma-4-26b-a4b"]

  - model_name: diagram
    litellm_params:
      model: openai/Molmo2-8B
      api_base: http://transformers:5000/v1
      api_key: not-needed
      timeout: 600
    model_info:
      description: "Alias: diagram -> Molmo2-8B figure pointing specialist -> Gemma 4 26B-A4B Vision"
      capabilities: ["diagram", "grounding", "alias"]
      tier: local
      fallback_chain: ["local/vision/molmo2-8b", "local/ocr/gemma-4-26B-A4B-vision"]

  - model_name: gaelic
    litellm_params:
      model: openai/unsloth/gemma-4-26B-A4B-it-GGUF
      api_base: {UNSLOTH_API_BASE}
      api_key: os.environ/UNSLOTH_API_KEY
      timeout: 600
    model_info:
      description: "Alias: gaelic -> Gemma 4 26B-A4B (6 Celtic languages) -> Gemma 4 E4B"
      capabilities: ["gaelic", "multilingual", "vision", "alias"]
      tier: local
      fallback_chain: ["gemma-4-26b-a4b", "gemma-4-e4b"]

  - model_name: irish
    litellm_params:
      model: openai/UCCIX-Mistral-24B
      api_base: http://transformers:5000/v1
      api_key: not-needed
      timeout: 600
    model_info:
      description: "Alias: irish -> UCCIX-Mistral-24B (Modern Irish path) -> Gemma 4 26B-A4B"
      capabilities: ["irish", "gaelic", "text", "alias"]
      tier: local
      fallback_chain: ["local/vision/uccix-mistral-24b", "gemma-4-26b-a4b"]

  - model_name: embedding-bge-m3
    litellm_params:
      model: gemini/gemini-embedding-2-preview
      api_key: os.environ/GEMINI_API_KEY
      timeout: 180
    model_info:
      description: "Alias: embedding-bge-m3 -> Gemini Embedding 2 Preview -> EmbeddingGemma 300M"
      capabilities: ["embedding", "alias"]
      tier: ultra
      fallback_chain: ["gemini-embedding-2-preview", "embeddinggemma-300m"]

"""


def render_router_settings() -> str:
    return """router_settings:
  num_retries: 3
  timeout: 600
  retry_policy: exponential_backoff_retry

  fallbacks:
    - default: [vertex/gemini-3.5-flash, gemma-4-26b-a4b, gemma-4-e4b]
    - strong: [vertex/gemini-2.5-pro, gemma-4-26b-a4b]
    - fast: [vertex/gemini-3.5-flash, gemma-4-e4b]
    - vision: [vertex/gemini-3.5-flash, local/ocr/gemma-4-26B-A4B-vision, gemma-4-e4b]
    - ocr: [vertex/gemini-3.5-flash, local/ocr/gemma-4-26B-A4B-vision, local/vision/olmocr-2-7b-1025]
    - extract: [vertex/gemini-3.5-flash, gemma-4-26b-a4b, gemma-4-12b]
    - math: [vertex/gemini-2.5-pro, gemma-4-26b-a4b]
    - gemini-3.5-flash-aistudio: [vertex/gemini-3.5-flash, gemma-4-26b-a4b, gemma-4-e4b]
    - gemini-4-carbon-aistudio: [vertex/gemini-2.5-pro, gemma-4-26b-a4b]
    - gemini-4-neon-aistudio: [vertex/gemini-3.5-flash, local/ocr/gemma-4-26B-A4B-vision]

  contexts:
    - priority: 0
      content_policy: "irish-curriculum"
      fallbacks:
        - default: [vertex/gemini-3.5-flash, gemma-4-26b-a4b]
        - vision: [vertex/gemini-3.5-flash, local/ocr/gemma-4-26B-A4B-vision]

litellm_settings:
  drop_params: true
  set_verbose: false
  telemetry: false
  cache: false
"""


def generate_config() -> str:
    out = StringIO()
    out.write(render_header())
    out.write(render_cloud_tiers())
    out.write(render_unsloth_gemma4())
    out.write(render_specialist_ocr_and_irish())
    out.write(render_aliases())
    out.write(render_router_settings())
    return out.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help=f"Write directly to {DEFAULT_CONFIG_PATH} instead of stdout",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help=f"Target config path when --write is set (default: {DEFAULT_CONFIG_PATH})",
    )
    args = parser.parse_args()

    generated = generate_config()
    if args.write:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(generated, encoding="utf-8")
        print(f"Wrote deterministic LiteLLM config to {args.output}")
    else:
        sys.stdout.write(generated)
    return 0


if __name__ == "__main__":
    sys.exit(main())
