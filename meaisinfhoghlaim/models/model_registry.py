"""
Unified model registry for the Cianfhoghlaim platform (post-`centralized-model-registry` change, 2026-08-15).

The single source of truth for **all** AI / agentic / LLM / VLM / OCR /
embedder / reranker / image-gen / voice / translation model choices
across the platform. This module extends the existing 22-entry
`VISION_MODELS` (in `meaisinfhoghlaim.models.registry`) to cover the
other 4 model families:

1. ``ocr_vision`` — the existing 22-entry ``VISION_MODELS`` (subset view)
2. ``text_llm`` — the 9 LiteLLM M3 chokepoint aliases + agent defaults
3. ``embedder`` — the 3 sentence-transformer models (BGE-M3 + BGE-large + MiniLM)
4. ``rerank`` — the 3 rerank providers (Jina + Cohere + Aliyun)
5. ``image_gen`` — the 5 image-gen models (flux2-dev + z-image-turbo + qwen-image + sdxl + fibo)
6. ``voice`` — the 5 voice/ASR/TTS models (whisper-large + wav2vec2-irish + chatterbox + aba-tts)
7. ``translation`` — the 3 translation models (opus-mt + m2m100 + nllb)

The canonical API is the 2-axis key (family, role). Consumers resolve
a specific model via:

    MODEL_REGISTRY.resolve("text_llm", "default")           # -> "minimax-m3"
    MODEL_REGISTRY.resolve("ocr_vision", "diagram")         # -> "molmo2-8b"
    MODEL_REGISTRY.resolve("voice", "tts")                 # -> "ResembleAI/chatterbox"
    MODEL_REGISTRY.filter(family="embedder")                # -> list of 3 entries

This module is the canonical home for the
`centralized-model-registry` openspec capability. The legacy
``meaisinfhoghlaim.models.registry.VISION_MODELS`` remains a subset
view via ``MODEL_REGISTRY.filter(family="ocr_vision")`` — no
breaking change.

Reference: openspec/changes/2026-08-15-centralized-model-schema-registry-and-deployment-control-panel-v1/
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, ClassVar, Literal

# Re-export the existing 22-entry VISION_MODELS so they remain
# importable from this module too (the canonical home for the unified
# MODEL_REGISTRY).
from meaisinfhoghlaim.models.registry import (
    CLASSICAL_OCR,
    TEXT_MODELS,
    VISION_MODELS,
)

# ─── Model families + roles ────────────────────────────────────────────────


ModelFamily = Literal[
    "ocr_vision",
    "text_llm",
    "embedder",
    "rerank",
    "image_gen",
    "voice",
    "translation",
    "decision_system1",
    "tabular_fm",
]


ModelRole = str  # Free-form within each family (e.g. "default", "diagram",
                 # "tts", "strong", "fast"). Each family has its own
                 # canonical role vocabulary documented in the family
                 # section below.


# ─── Profile gate (per the gemini_hackathon refocus) ──────────────────────
#
# Per the 2026-08-31-cianfhoghlaim-v5-opencode-model-priority-v1 change.
# `MODEL_PROFILE` (env var) gates the public_model_roster: hackathon
# exposes the Gemma-4 + Gemini-3.5 chain; dev keeps the BIEP
# MiniMax-M3 chokepoint. Lifted from gemini_hackathon/model_registry.py
# so cianfhoghlaim and gemini_hackathon share the same convention.

ModelProfile = Literal["ultra", "hackathon", "dev", "both"]
"""Which `MODEL_PROFILE` exposes an entry.

- ``ultra``     — canonical Google AI Ultra + Vertex AI + Unsloth Studio Gemma 4 profile.
- ``hackathon`` — exposed when ``MODEL_PROFILE=hackathon`` (the
  Gemma-4 + Gemini-3.5 chain; mirrors gemini_hackathon profile).
- ``dev``       — exposed only when ``MODEL_PROFILE=dev``. Never public.
- ``both``      — exposed under all profiles (``ultra``, ``hackathon``, ``dev``).
"""

GOOGLE_AI_ULTRA_MODELS: tuple[str, ...] = (
    "gemini-4-carbon-aistudio",
    "gemini-4-neon-aistudio",
    "gemini-4-hydrogen-aistudio",
    "gemini-3.5-flash-aistudio",
    "gemini-3.5-flash-lite",
    "gemini-embedding-2-preview",
)

FALLBACK_CHAIN_TEXT_LLM: tuple[str, ...] = (
    "gemini-4-neon-aistudio",
    "gemini-3.5-flash-aistudio",
    "gemini-3.5-flash",
    "gemma-4-26b-a4b",
    "gemma-4-e4b",
)

FALLBACK_CHAIN_VISION_LLM: tuple[str, ...] = (
    "gemini-4-neon-aistudio",
    "gemini-3.5-flash-aistudio",
    "gemini-3.5-flash",
    "gemma-4-26b-a4b",
    "gemma-4-e4b",
)


# ─── The unified entry dataclass ───────────────────────────────────────────


@dataclass
class ModelRegistryEntry:
    """A single entry in the unified `MODEL_REGISTRY`.

    Attributes:
        key: Canonical model identifier (e.g. ``"minimax-m3"``,
            ``"BAAI/bge-m3"``, ``"gemma-4-26b-a4b"``). Unique within the
            registry.
        family: One of the 7 ``ModelFamily`` literals.
        role: Free-form string within the family
            (e.g. ``"default"``, ``"diagram"``, ``"tts"``).
        display_name: Human-readable name for UI surfaces.
        unsloth_id: The Unsloth GGUF ID if available (None otherwise).
        mlx_id: The MLX-community GGUF ID if available.
        upstream_id: The canonical upstream HF ID.
        backend: The runtime backend
            (LITELLM / MLX / TRANSFORMERS / LLAMASWAP / DOCLING /
            UNSTRACT for OCR; HF / OPENAI / LOCAL for text_llm; etc.).
        available: Whether the model is currently available in this
            deployment. False for deprecated entries
            (e.g. ``uccix-llama2-13b``).
        litellm_alias: The LiteLLM alias for this model
            (e.g. ``"minimax-m3"``, ``"openai/unsloth/gemma-4-26b-a4b"``).
            None if not routed via LiteLLM.
        env_var: Environment variable name to override the model name
            at runtime (e.g. ``"OPENCODE_GO_MODEL"``).
        notes: Free-form documentation.
        languages: Languages this model is specialized for (None =
            language-agnostic).
        profile: Profile gate — see :data:`ModelProfile`. Default
            ``"both"`` for backward compatibility with the v4 registry.
        capabilities: Free-form capability tags (``"chat"``, ``"ocr"``…).
    """

    key: str
    family: ModelFamily
    role: str
    display_name: str
    unsloth_id: str | None
    mlx_id: str | None
    upstream_id: str
    backend: str
    available: bool
    litellm_alias: str | None = None
    env_var: str | None = None
    notes: str = ""
    languages: list[str] | None = None
    profile: ModelProfile = "both"
    capabilities: tuple[str, ...] = ()


# ─── The 5 model families ──────────────────────────────────────────────────


# 1. ocr_vision — pull from the existing VISION_MODELS dict
def _ocr_vision_entries() -> dict[str, ModelRegistryEntry]:
    """Project the 22-entry VISION_MODELS into ModelRegistryEntry form.

    Each VISION_MODELS key maps to one entry with role derived from the
    existing `role: ModelRole` field on OCRModel
    (tier1_heavy | tier2_medium | tier3_light | specialist | legacy).
    """
    entries: dict[str, ModelRegistryEntry] = {}
    for vkey, vmodel in VISION_MODELS.items():
        # vmodel.role is a Literal[...] string (not an enum), so we
        # read it as a plain string.
        role_str = getattr(vmodel, "role", "specialist")
        if hasattr(role_str, "value"):  # backwards-compat if it's an enum
            role_str = role_str.value
        # Map the tier to a (family, role) pair
        role_map = {
            "tier1_heavy": "primary",
            "tier2_medium": "default",
            "tier3_light": "lightweight",
            "specialist": "specialist",
            "legacy": "legacy",
        }
        role = role_map.get(role_str, role_str)
        # vmodel.backend is a ModelBackend enum OR a string
        backend_raw = getattr(vmodel, "backend", "unknown")
        backend_val = backend_raw.value if hasattr(backend_raw, "value") else str(backend_raw)
        entries[vkey] = ModelRegistryEntry(
            key=vkey,
            family="ocr_vision",
            role=role,
            display_name=getattr(vmodel, "name", vkey),
            unsloth_id=getattr(vmodel, "unsloth_id", None),
            mlx_id=getattr(vmodel, "mlx_id", None),
            upstream_id=getattr(vmodel, "upstream_id", vkey),
            backend=backend_val,
            available=getattr(vmodel, "available", True),
            litellm_alias=f"local/vision/{vkey}" if getattr(vmodel, "available", True) else None,
            notes=getattr(vmodel, "notes", ""),
        )
    entries["comic-scholarship-vlm"] = ModelRegistryEntry(
        key="comic-scholarship-vlm",
        family="ocr_vision",
        role="comic_scholarship",
        display_name="Comic Scholarship & Tuatha Media-Intel VLM (3-Tier Gemini -> Vertex -> Gemma 4)",
        unsloth_id="unsloth/gemma-4-26B-A4B-it-GGUF",
        mlx_id=None,
        upstream_id="google/gemma-4-26B-A4B-it",
        backend="unsloth_studio",
        available=True,
        litellm_alias="local/ocr/gemma-4-26B-A4B-vision",
        env_var="UNSLOTH_BASE_URL",
        profile="both",
        capabilities=("ocr", "vision", "comic_attribution", "palette_analysis"),
        notes=(
            "Canonical 3-tier comic capture VLM role: routes via MediaIntelPrimary "
            "(Gemini AI Studio -> Vertex AI -> local Unsloth Studio Gemma 4 :8888/v1) for "
            "series/creator attribution, palette/art grammar, and Tuatha MMO descriptors."
        ),
    )
    entries["hades-boon-vlm"] = ModelRegistryEntry(
        key="hades-boon-vlm",
        family="ocr_vision",
        role="hades_boon",
        display_name="Hades Boon UI & Iconography VLM (Unsloth Gemma 4 E4B :8888)",
        unsloth_id="unsloth/gemma-4-E4B-it-GGUF",
        mlx_id=None,
        upstream_id="google/gemma-4-E4B-it",
        backend="unsloth_studio",
        available=True,
        litellm_alias="local/unsloth/gemma-4-e4b",
        env_var="UNSLOTH_BASE_URL",
        profile="both",
        capabilities=("vision", "ui_grammar", "palette_analysis"),
        notes=(
            "Fast multimodal VLM role for Hades-inspired boon card & progression "
            "descriptor extraction via Unsloth Studio (http://localhost:8888/v1)."
        ),
    )
    entries["media-descriptor-vlm"] = ModelRegistryEntry(
        key="media-descriptor-vlm",
        family="ocr_vision",
        role="media_descriptor",
        display_name="Cross-Media Descriptor VLM (Unsloth Gemma 4 E4B :8888)",
        unsloth_id="unsloth/gemma-4-E4B-it-GGUF",
        mlx_id=None,
        upstream_id="google/gemma-4-E4B-it",
        backend="unsloth_studio",
        available=True,
        litellm_alias="local/unsloth/gemma-4-e4b",
        env_var="UNSLOTH_BASE_URL",
        profile="both",
        capabilities=("vision", "multimodal", "media_intel"),
        notes=(
            "Description-only cross-media design pattern VLM via Unsloth Studio "
            "(http://localhost:8888/v1, unsloth/gemma-4-E4B-it-GGUF)."
        ),
    )
    entries["xmen-scene-vlm"] = ModelRegistryEntry(
        key="xmen-scene-vlm",
        family="ocr_vision",
        role="xmen_scene",
        display_name="Hickman Infographic & X-Men Scene VLM (Unsloth Gemma 4 26B-A4B :8888)",
        unsloth_id="unsloth/gemma-4-26B-A4B-it-GGUF",
        mlx_id=None,
        upstream_id="google/gemma-4-26B-A4B-it",
        backend="unsloth_studio",
        available=True,
        litellm_alias="local/ocr/gemma-4-26B-A4B-vision",
        env_var="UNSLOTH_BASE_URL",
        profile="both",
        capabilities=("ocr", "vision", "diagram", "typography_grid"),
        notes=(
            "High-resolution typographic grid & Hickman data-page scene analyzer "
            "via Unsloth Studio (http://localhost:8888/v1, unsloth/gemma-4-26B-A4B-it-GGUF)."
        ),
    )
    entries["sol-particle-companion-vlm"] = ModelRegistryEntry(
        key="sol-particle-companion-vlm",
        family="ocr_vision",
        role="sol_particle_companion",
        display_name="Sol / Particle Companion VLM (Unsloth Gemma 4 E4B :8888)",
        unsloth_id="unsloth/gemma-4-E4B-it-GGUF",
        mlx_id=None,
        upstream_id="google/gemma-4-E4B-it",
        backend="unsloth_studio",
        available=True,
        litellm_alias="local/unsloth/gemma-4-e4b",
        env_var="UNSLOTH_BASE_URL",
        profile="both",
        capabilities=("vision", "particle_fx", "palette_analysis"),
        notes=(
            "Lightweight particle-effect & GBA/cel-shaded companion descriptor VLM "
            "via Unsloth Studio (http://localhost:8888/v1, unsloth/gemma-4-E4B-it-GGUF)."
        ),
    )
    entries["syllabus-diagram-vlm"] = ModelRegistryEntry(
        key="syllabus-diagram-vlm",
        family="ocr_vision",
        role="syllabus_diagram",
        display_name="Syllabus Apparatus & Scientific Diagram VLM (Unsloth Gemma 4 26B-A4B :8888)",
        unsloth_id="unsloth/gemma-4-26B-A4B-it-GGUF",
        mlx_id=None,
        upstream_id="google/gemma-4-26B-A4B-it",
        backend="unsloth_studio",
        available=True,
        litellm_alias="local/ocr/gemma-4-26B-A4B-vision",
        env_var="UNSLOTH_BASE_URL",
        profile="both",
        capabilities=("ocr", "vision", "diagram", "tables", "latex", "gaelic"),
        notes=(
            "Bilingual scientific apparatus, CS infographic & Maths figure extraction VLM "
            "via Unsloth Studio (http://localhost:8888/v1, unsloth/gemma-4-26B-A4B-it-GGUF)."
        ),
    )
    return entries


# 2. text_llm — the LiteLLM M3 chokepoint + agent defaults + text-only
#    re-exports of VISION_MODELS
def _text_llm_entries() -> dict[str, ModelRegistryEntry]:
    entries: dict[str, ModelRegistryEntry] = {
        # Tombstoned legacy OpenCode-Go M3 chokepoint keywords
        "kimi-k2.6": ModelRegistryEntry(
            key="kimi-k2.6",
            family="text_llm",
            role="kimi",
            display_name="Kimi K2.6 (M3 chokepoint) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="kimi-k2.6",
            backend="opencode_go",
            available=False,
            litellm_alias=None,
            env_var="KIMI_K2_MODEL",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: OpenCode Go retired in favor of Google AI Ultra -> Vertex -> Unsloth Gemma 4.",
        ),
        "glm-5.1": ModelRegistryEntry(
            key="glm-5.1",
            family="text_llm",
            role="glm",
            display_name="GLM 5.1 (M3 chokepoint) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="glm-5.1",
            backend="opencode_go",
            available=False,
            litellm_alias=None,
            env_var="GLM_5_MODEL",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: OpenCode Go retired in favor of Google AI Ultra -> Vertex -> Unsloth Gemma 4.",
        ),
        "legacy-opencode-minimax-m2.5": ModelRegistryEntry(
            key="legacy-opencode-minimax-m2.5",
            family="text_llm",
            role="legacy_m2",
            display_name="minimax M2.5 (M3 chokepoint) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="minimax-m2.5",
            backend="opencode_go",
            available=False,
            litellm_alias=None,
            env_var="MINIMAX_M2_MODEL",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: OpenCode Go retired in favor of Google AI Ultra -> Vertex -> Unsloth Gemma 4.",
        ),
        "mimo-v2.5": ModelRegistryEntry(
            key="mimo-v2.5",
            family="text_llm",
            role="mimo",
            display_name="MiMo v2.5 (M3 chokepoint) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="mimo-v2.5",
            backend="opencode_go",
            available=False,
            litellm_alias=None,
            env_var="MIMO_MODEL",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: OpenCode Go retired in favor of Google AI Ultra -> Vertex -> Unsloth Gemma 4.",
        ),
        "legacy-opencode-deepseek-v4-flash": ModelRegistryEntry(
            key="legacy-opencode-deepseek-v4-flash",
            family="text_llm",
            role="legacy_deepseek",
            display_name="DeepSeek V4 Flash (M3 chokepoint) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="deepseek-v4-flash",
            backend="opencode_go",
            available=False,
            litellm_alias=None,
            env_var="DEEPSEEK_MODEL",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: OpenCode Go retired in favor of Google AI Ultra -> Vertex -> Unsloth Gemma 4.",
        ),
        "minimax-m3": ModelRegistryEntry(
            key="minimax-m3",
            family="text_llm",
            role="legacy_minimax",
            display_name="minimax M3 (legacy container alias) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="minimax-m3",
            backend="opencode_go",
            available=False,
            litellm_alias=None,
            env_var="MINIMAX_BASE_URL",
            profile="dev",
            notes=(
                "TOMBSTONED 2026-12-08: Superseded by Google AI Ultra "
                "gemini-3.5-flash-aistudio -> gemini-3.5-flash (Vertex) -> gemma-4-26b-a4b (Unsloth)."
            ),
        ),
        # ── Google AI Ultra Tier 1 + Canonical 3-Tier Chain (2026-12-08) ──
        "gemini-4-carbon-aistudio": ModelRegistryEntry(
            key="gemini-4-carbon-aistudio",
            family="text_llm",
            role="strong",
            display_name="Gemini 4 Carbon (Google AI Ultra, Tier 1 Strong/Reasoning)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="google/gemini-2.5-pro",
            backend="aistudio",
            available=True,
            litellm_alias="gemini-4-carbon-aistudio",
            env_var="GEMINI_STRONG_MODEL",
            profile="both",
            notes=(
                "Google AI Ultra Tier 1 flagship reasoning & long-context model "
                "(backed by GEMINI_STRONG_MODEL / gemini-2.5-pro). Resolves "
                "text_llm roles: strong, reasoning, long_context."
            ),
            capabilities=("chat", "reasoning", "function_calling", "json_mode", "long_context"),
        ),
        "gemini-4-neon-aistudio": ModelRegistryEntry(
            key="gemini-4-neon-aistudio",
            family="text_llm",
            role="default",
            display_name="Gemini 4 Neon (Google AI Ultra, Tier 1 Default & Multimodal)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="google/gemini-3.5-flash",
            backend="aistudio",
            available=True,
            litellm_alias="gemini-4-neon-aistudio",
            env_var="GEMINI_PRIMARY_MODEL",
            profile="both",
            notes=(
                "Canonical Tier 1 default & native multimodal workhorse across "
                "Cianfhoghlaim (backed by GEMINI_PRIMARY_MODEL). Resolves "
                "text_llm roles: default, multimodal."
            ),
            capabilities=("chat", "vision", "multimodal", "function_calling", "json_mode", "long_context"),
        ),
        "gemini-4-hydrogen-aistudio": ModelRegistryEntry(
            key="gemini-4-hydrogen-aistudio",
            family="text_llm",
            role="fast",
            display_name="Gemini 4 Hydrogen (Google AI Ultra, Tier 1 Fast/Lite)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="google/gemini-3.5-flash-lite",
            backend="aistudio",
            available=True,
            litellm_alias="gemini-4-hydrogen-aistudio",
            env_var="GEMINI_FAST_MODEL",
            profile="both",
            notes=(
                "Google AI Ultra Tier 1 high-throughput fast/lite model "
                "(backed by GEMINI_FAST_MODEL). Used for parallel sweeps, "
                "classification, and fast Pydantic v2 extraction paths."
            ),
            capabilities=("chat", "function_calling", "json_mode"),
        ),
        "gemini-3.5-flash": ModelRegistryEntry(
            key="gemini-3.5-flash",
            family="text_llm",
            role="vertex_fallback",
            display_name="Gemini 3.5 Flash (Vertex AI, Tier 2 Cloud Fallback)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="gemini-3.5-flash",
            backend="vertex",
            available=True,
            litellm_alias="vertex/gemini-3.5-flash",
            env_var="GOOGLE_CLOUD_PROJECT",
            profile="both",
            notes=(
                "Tier 2 in the canonical 3-step chain (Google AI Ultra -> Vertex AI -> Unsloth Gemma 4)."
            ),
            capabilities=("chat", "function_calling", "json_mode", "long_context"),
        ),
        "gemini-3.5-flash-aistudio": ModelRegistryEntry(
            key="gemini-3.5-flash-aistudio",
            family="text_llm",
            role="aistudio_fallback",
            display_name="Gemini 3.5 Flash (AI Studio, Tier 1 Fallback)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="gemini-3.5-flash",
            backend="aistudio",
            available=True,
            litellm_alias="gemini/gemini-3.5-flash",
            env_var="GEMINI_API_KEY",
            profile="both",
            notes=(
                "Tier 1 AI Studio fallback behind gemini-4-neon-aistudio. "
                "Falls back to Vertex AI (gemini-3.5-flash) then Local Unsloth Studio Gemma 4."
            ),
            capabilities=("chat", "function_calling", "json_mode", "long_context"),
        ),
        "gemini-3.5-flash-lite": ModelRegistryEntry(
            key="gemini-3.5-flash-lite",
            family="text_llm",
            role="lite_fallback",
            display_name="Gemini 3.5 Flash Lite (AI Studio, Tier 1 Fast Fallback)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="gemini-3.5-flash-lite",
            backend="aistudio",
            available=True,
            litellm_alias="gemini/gemini-3.5-flash-lite",
            env_var="GEMINI_API_KEY",
            profile="both",
            notes=(
                "Tier 1 fast/lite fallback behind gemini-4-hydrogen-aistudio. "
                "Lower cost / higher throughput for high-volume Pydantic v2 extraction sweeps."
            ),
            capabilities=("chat", "json_mode"),
        ),
        "gemini-2.5-flash": ModelRegistryEntry(
            key="gemini-2.5-flash",
            family="text_llm",
            role="alt",
            display_name="Gemini 2.5 Flash (Vertex AI, ADK-examples compat)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="gemini-2.5-flash",
            backend="vertex",
            available=True,
            litellm_alias="vertex/gemini-2.5-flash",
            env_var="GOOGLE_CLOUD_PROJECT",
            profile="both",
            notes=(
                "Compatibility tier for Agent Development Kit examples using gemini-2.5-flash."
            ),
            capabilities=("chat", "function_calling", "json_mode"),
        ),
        # ── Tier 3 Gemma 4 (Unsloth Studio local Metal GPU primary) ──
        "gemma-4-26b-a4b": ModelRegistryEntry(
            key="gemma-4-26b-a4b",
            family="text_llm",
            role="fallback",
            display_name="Gemma 4 26B-A4B (Unsloth Studio, Tier 3 primary)",
            unsloth_id="unsloth/gemma-4-26B-A4B-it-GGUF",
            mlx_id=None,
            upstream_id="google/gemma-4-26B-A4B-it",
            backend="unsloth_studio",
            available=True,
            litellm_alias="local/unsloth/gemma-4-26b-a4b",
            env_var="UNSLOTH_BASE_URL",
            profile="both",
            notes=(
                "Tier 3 primary local fallback & air-gapped primary via native macOS Unsloth Studio (:8888/v1 Metal GPU)."
            ),
            capabilities=("chat", "function_calling"),
        ),
        "gemma-4-12b": ModelRegistryEntry(
            key="gemma-4-12b",
            family="text_llm",
            role="fallback_medium",
            display_name="Gemma 4 12B (Unsloth Studio, Tier 3 medium)",
            unsloth_id="unsloth/gemma-4-12B-it-GGUF",
            mlx_id=None,
            upstream_id="google/gemma-4-12B-it",
            backend="unsloth_studio",
            available=True,
            litellm_alias="local/unsloth/gemma-4-12b",
            env_var="UNSLOTH_BASE_URL",
            profile="both",
            notes=(
                "Tier 3 medium 12B unified Gemma 4 via Unsloth Studio (:8888/v1 Metal GPU)."
            ),
            capabilities=("chat", "function_calling"),
        ),
        "gemma-4-e4b": ModelRegistryEntry(
            key="gemma-4-e4b",
            family="text_llm",
            role="fallback_light",
            display_name="Gemma 4 E4B (Unsloth Studio, Tier 3 light)",
            unsloth_id="unsloth/gemma-4-E4B-it-GGUF",
            mlx_id=None,
            upstream_id="google/gemma-4-E4B-it",
            backend="unsloth_studio",
            available=True,
            litellm_alias="local/unsloth/gemma-4-e4b",
            env_var="UNSLOTH_BASE_URL",
            profile="both",
            notes=(
                "Tier 3 light (~5GB UD-Q4_K_XL); fast cold-start local Gemma 4 via Unsloth Studio (:8888/v1)."
            ),
            capabilities=("chat",),
        ),
        "qwen3.6-35b-a3b": ModelRegistryEntry(
            key="qwen3.6-35b-a3b",
            family="text_llm",
            role="reasoner_local",
            display_name="Qwen3.6 35B-A3B MoE (opt-in local vLLM/SGLang)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="Qwen/Qwen3.6-35B-A3B",
            backend="vllm_sglang",
            available=False,
            litellm_alias="local/vllm/qwen3.6-35b-a3b",
            env_var="CIANCHOSAINT_REASONER_BASE_URL",
            profile="both",
            notes=(
                "Opt-in zero-cloud-egress Zone B spatial SQL & Graphiti reasoner via local vLLM (>=0.19) "
                "or SGLang (>=0.5.10) on :8889/v1 (--reasoning-parser qwen3 --tool-call-parser qwen3_coder). "
                "3B active params (~18-24 GB VRAM); do not co-run with gemma-4-26b-a4b on <=32 GB unified memory."
            ),
            capabilities=("chat", "function_calling", "reasoning"),
        ),
        "gemma-4-e2b": ModelRegistryEntry(
            key="gemma-4-e2b",
            family="text_llm",
            role="fallback_edge",
            display_name="Gemma 4 E2B (Unsloth Studio, Tier 3 edge)",
            unsloth_id="unsloth/gemma-4-E2B-it-GGUF",
            mlx_id=None,
            upstream_id="google/gemma-4-E2B-it",
            backend="unsloth_studio",
            available=True,
            litellm_alias="local/unsloth/gemma-4-e2b",
            env_var="UNSLOTH_BASE_URL",
            profile="both",
            notes=(
                "Tier 3 edge (~3GB); ultra-low-latency local Gemma 4 via Unsloth Studio (:8888/v1)."
            ),
            capabilities=("chat",),
        ),
        "gemma-3-27b-it": ModelRegistryEntry(
            key="gemma-3-27b-it",
            family="text_llm",
            role="local_fallback",
            display_name="Gemma 3 27B IT (Unsloth Studio, dev benchmark)",
            unsloth_id="unsloth/gemma-3-27B-it-GGUF",
            mlx_id=None,
            upstream_id="google/gemma-3-27B-it",
            backend="unsloth_studio",
            available=True,
            litellm_alias="openai/unsloth/gemma-3-27b-it",
            env_var="UNSLOTH_BASE_URL",
            profile="dev",
            notes=(
                "Dev-profile Gemma 3 prior-generation benchmark. Used in "
                "the comparison harness to grade Gemma 4 improvements."
            ),
            capabilities=("chat",),
        ),
        "gemma-2-9b": ModelRegistryEntry(
            key="gemma-2-9b",
            family="text_llm",
            role="local_fallback_old",
            display_name="Gemma 2 9B (Unsloth Studio, dev baseline)",
            unsloth_id="unsloth/gemma-2-9b",
            mlx_id=None,
            upstream_id="google/gemma-2-9b",
            backend="unsloth_studio",
            available=True,
            litellm_alias="openai/unsloth/gemma-2-9b",
            env_var="UNSLOTH_BASE_URL",
            profile="dev",
            notes=(
                "Dev-profile Gemma 2 baseline for the comparison harness. "
                "Smaller + cheaper than the Gemma 4 family; useful for fast "
                "iteration on the dev harness."
            ),
            capabilities=("chat",),
        ),
        # ── Qwen token plan (Qwen Cloud, served via DashScope) ──
        # Per openspec/changes/2026-08-06-token-plan-apis-lc-doc-pipeline-
        # and-edge-tls-remediation-v1/specs/centralized-model-registry/spec.md.
        # backend="dashscope" is a direct hosted-API call to DashScope's
        # OpenAI-compatible endpoint (mirrors the "anthropic" / "openai" /
        # "google" hosted-API backend convention used below) — NOT
        # "opencode_go" (that's the OpenCode Zen gateway used by minimax-m3
        # and the M3 chokepoint keywords) and NOT "llama-swap" (that's the
        # local GGUF path used by qwen3.6-27b-mtp just below). The base URL
        # is env-driven via DASHSCOPE_BASE_URL — never hardcoded here.
        "qwen3.7-plus": ModelRegistryEntry(
            key="qwen3.7-plus",
            family="text_llm",
            role="token_plan_primary",
            display_name="Qwen 3.7 Plus (DashScope token plan, primary) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="qwen/qwen3.7-plus",
            backend="dashscope",
            available=False,
            litellm_alias="dashscope/qwen3.7-plus",
            env_var="DASHSCOPE_API_KEY",
            profile="both",
            notes=(
                "TOMBSTONED 2026-08-31 per the "
                "2026-08-31-cianfhoghlaim-v5-opencode-model-priority-v1 change. "
                "Qwen Cloud token-plan deprioritised in favour of the "
                "gemini_hackathon Gemma + Gemini refocus. "
                "Redirect: gemma-4-26b-a4b (text_llm/fallback, unsloth_studio). "
                "schemas_src/clients.py `ExtractQwenCrossCheck` block also removed. "
                "The opencode `qwen` provider is gone from opencode.json."
            ),
        ),
        "qwen3-coder-next": ModelRegistryEntry(
            key="qwen3-coder-next",
            family="text_llm",
            role="token_plan_coding",
            display_name="Qwen3 Coder Next (DashScope token plan, coding) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="qwen/qwen3-coder-next",
            backend="dashscope",
            available=False,
            litellm_alias="dashscope/qwen3-coder-next",
            env_var="DASHSCOPE_API_KEY",
            profile="both",
            notes=(
                "TOMBSTONED 2026-08-31. Redirect: gemma-4-e4b (text_llm/fallback_light). "
                "Was used by the opencode `qwen` provider for coding-agent tasks; "
                "now replaced by minimax-coding-plan/MiniMax-M3 (frontend-apps/structured/dagster)."
            ),
        ),
        "qwen3.6-27b-mtp": ModelRegistryEntry(
            key="qwen3.6-27b-mtp",
            family="text_llm",
            role="legacy_qwen_strong",
            display_name="Qwen 3.6 27B MTP (local GGUF) [TOMBSTONED]",
            unsloth_id="unsloth/Qwen3.6-27B-MTP-GGUF",
            mlx_id=None,
            upstream_id="Qwen/Qwen3.6-27B",
            backend="llama-swap",
            available=False,
            litellm_alias=None,
            env_var=None,
            profile="dev",
            notes=(
                "TOMBSTONED 2026-08-31 / 2026-12-08. Redirect: gemini-4-carbon-aistudio (text_llm/strong) / gemma-4-26b-a4b."
            ),
        ),
        "uccix-mistral-24b": ModelRegistryEntry(
            key="uccix-mistral-24b",
            family="text_llm",
            role="irish",
            display_name="UCCIX Mistral 24B (Modern Irish path)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="ReliableAI/UCCIX-Mistral-24B",
            backend="transformers",
            available=True,
            litellm_alias=None,
            env_var=None,
            languages=["ga"],
            notes=(
                "Modern Irish-language text model (transformers-backed). "
                "Used by the agent fleet when language='ga' (replaces the "
                "deprecated uccix-llama2-13b)."
            ),
        ),
        "uccix-llama-3.1-8b": ModelRegistryEntry(
            key="uccix-llama-3.1-8b",
            family="text_llm",
            role="irish_fast",
            display_name="UCCIX Llama 3.1 8B (Irish fast path)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="ReliableAI/UCCIX-Llama-3.1-8B",
            backend="transformers",
            available=True,
            litellm_alias=None,
            env_var=None,
            languages=["ga"],
            notes=(
                "Fast Irish-language text model (transformers-backed). "
                "Used when language='ga' and a faster response is needed."
            ),
        ),
        "uccix-llama2-13b": ModelRegistryEntry(
            key="uccix-llama2-13b",
            family="text_llm",
            role="irish_legacy",
            display_name="UCCIX Llama2 13B (DEPRECATED)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="ReliableAI/UCCIX-Llama2-13B-Instruct",
            backend="litellm",
            available=False,
            litellm_alias=None,
            env_var=None,
            languages=["ga"],
            notes=(
                "DEPRECATED 2026-08-15. Was in agents/adk/tuatha_config.py:25 "
                "but the canonical registry marks it available=False. "
                "Migrate to uccix-mistral-24b or uccix-llama-3.1-8b."
            ),
        ),
        "claude-sonnet-4-20250514": ModelRegistryEntry(
            key="claude-sonnet-4-20250514",
            family="text_llm",
            role="legacy_claude_long_context",
            display_name="Claude Sonnet 4 (long-context) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="anthropic/claude-sonnet-4-20250514",
            backend="anthropic",
            available=False,
            litellm_alias=None,
            env_var="ANTHROPIC_API_KEY",
            profile="dev",
            notes=(
                "TOMBSTONED 2026-12-08: replaced by gemini-4-carbon-aistudio (Google AI Ultra)."
            ),
        ),
        "gpt-4o-mini": ModelRegistryEntry(
            key="gpt-4o-mini",
            family="text_llm",
            role="legacy_gpt4o_fast",
            display_name="GPT-4o-mini (fast) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="openai/gpt-4o-mini",
            backend="openai",
            available=False,
            litellm_alias=None,
            env_var="OPENAI_API_KEY",
            profile="dev",
            notes=(
                "TOMBSTONED 2026-12-08: replaced by gemini-3.5-flash-lite (Google AI Ultra)."
            ),
        ),
        "gemini-2.5-pro": ModelRegistryEntry(
            key="gemini-2.5-pro",
            family="text_llm",
            role="strong_hosted",
            display_name="Gemini 2.5 Pro (Google ADK strong)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="google/gemini-2.5-pro",
            backend="google",
            available=True,
            litellm_alias="gemini/gemini-2.5-pro",
            env_var="GOOGLE_API_KEY",
            notes=(
                "Strong Google model used by the email_triage_agent. "
                "Requires GOOGLE_API_KEY in .infisical.env. Role was "
                "originally 'strong', duplicating qwen3.6-27b-mtp's role — "
                "since resolve() is a first-match linear scan, that made "
                "this entry permanently unreachable via resolve('text_llm', "
                "'strong'), which always returned qwen3.6-27b-mtp instead "
                "(that entry's own notes confirm this was the intended "
                "'strong' default for the agent fleet, so it keeps the "
                "role). Renamed to 'strong_hosted' (2026-08-07) so this "
                "entry is independently resolvable for callers who "
                "specifically want a hosted API model with no local-GGUF "
                "dependency, without changing existing resolve('text_llm', "
                "'strong') behavior."
            ),
        ),
        "email_triage_gemini_2_5_pro": ModelRegistryEntry(
            key="email_triage_gemini_2_5_pro",
            family="text_llm",
            role="email_triage_strong",
            display_name="Gemini 2.5 Pro (disambiguated email_triage_strong)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="google/gemini-2.5-pro",
            backend="google",
            available=True,
            litellm_alias="gemini/gemini-2.5-pro",
            env_var="EMAIL_TRIAGE_MODEL",
            notes=(
                "Disambiguated lookup for the email_triage_agent "
                "(`agents/adk/email_triage_agent.py:_email_triage_model`). "
                "The 2-key disambiguation was needed because the "
                "existing `text_llm/strong` role is the local Qwen "
                "3.6 27B MTP path (no Google API key required); the "
                "email_triage agent needs the Google path explicitly."
            ),
        ),
        "unsloth/gemma-3-4b-it-GGUF": ModelRegistryEntry(
            key="unsloth/gemma-3-4b-it-GGUF",
            family="text_llm",
            role="pdf_review_suggestion",
            display_name="Gemma 3 4B (Unsloth GGUF, pdf-review ZeroGPU)",
            unsloth_id="unsloth/gemma-3-4b-it-GGUF",
            mlx_id=None,
            upstream_id="google/gemma-3-4b-it",
            backend="transformers",
            available=True,
            litellm_alias=None,
            env_var="SUGGESTION_MODEL",
            notes=(
                "ZeroGPU inference for the pdf-review Space "
                "(`spaces/oideachais-pdf-review/app.py:39`). 4 GB GGUF; "
                "runs inside the @spaces.GPU worker boundary."
            ),
        ),
        "unsloth/gemma-4-26B-A4B-it-GGUF": ModelRegistryEntry(
            key="unsloth/gemma-4-26B-A4B-it-GGUF",
            family="text_llm",
            role="pdf_review_explanation",
            display_name="Gemma 4 26B-A4B (Unsloth GGUF, pdf-review ZeroGPU)",
            unsloth_id="unsloth/gemma-4-26B-A4B-it-GGUF",
            mlx_id=None,
            upstream_id="google/gemma-4-26B-A4B-it",
            backend="transformers",
            available=True,
            litellm_alias=None,
            env_var="EXPLANATION_MODEL",
            notes=(
                "ZeroGPU inference for the pdf-review Space "
                "(`spaces/oideachais-pdf-review/app.py:40`). 14 GB MoE; "
                "requires ZeroGPU large sizing per HuggingFace Spaces spec."
            ),
        ),
        # The 3 hackathon fallback roles — used by the hand-rolled HF
        # Inference chain in `spaces/_common/structured_client.py:69-71` when
        # the LiteLLM gateway is unreachable. Historical hardcoded HF
        # IDs preserved verbatim; consumers should migrate to the
        # canonical LiteLLM path in production.
        "Qwen/Qwen2.5-7B-Instruct": ModelRegistryEntry(
            key="Qwen/Qwen2.5-7B-Instruct",
            family="text_llm",
            role="hackathon_primary",
            display_name="Qwen 2.5 7B (hackathon HF primary) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="Qwen/Qwen2.5-7B-Instruct",
            backend="hf_inference",
            available=False,
            litellm_alias=None,
            env_var="HACKATHON_PRIMARY_MODEL",
            profile="dev",
            notes=(
                "TOMBSTONED 2026-12-08: replaced by gemini-3.5-flash-aistudio / gemma-4-e4b."
            ),
        ),
        "meta-llama/Llama-3.1-8B-Instruct": ModelRegistryEntry(
            key="meta-llama/Llama-3.1-8B-Instruct",
            family="text_llm",
            role="hackathon_fallback_1",
            display_name="Llama 3.1 8B (hackathon HF fallback 1) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="meta-llama/Llama-3.1-8B-Instruct",
            backend="hf_inference",
            available=False,
            litellm_alias=None,
            env_var="HACKATHON_FALLBACK_1_MODEL",
            profile="dev",
            notes=(
                "TOMBSTONED 2026-12-08: replaced by gemma-4-e4b."
            ),
        ),
        "google/gemma-2-9b-it": ModelRegistryEntry(
            key="google/gemma-2-9b-it",
            family="text_llm",
            role="hackathon_fallback_2",
            display_name="Gemma 2 9B IT (hackathon HF fallback 2)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="google/gemma-2-9b-it",
            backend="hf_inference",
            available=True,
            litellm_alias=None,
            env_var="HACKATHON_FALLBACK_2_MODEL",
            notes=(
                "Hand-rolled HF Inference fallback 2 in the 2026-06 hackathon "
                "chain (`spaces/_common/structured_client.py:71`)."
            ),
        ),
        # ── v6 (TOMBSTONED non-Gemma Unsloth text_llm entries — replaced by Gemma 4) ──
        "qwen3.8-27b": ModelRegistryEntry(
            key="qwen3.8-27b",
            family="text_llm",
            role="unsloth_fallback",
            display_name="Qwen 3.8 27B (Unsloth Studio) [TOMBSTONED]",
            unsloth_id="unsloth/Qwen3.8-27B-GGUF",
            mlx_id=None,
            upstream_id="Qwen/Qwen3.8-27B",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="UNSLOTH_API_KEY",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by gemma-4-26b-a4b.",
        ),
        "qwen3.8-2.4t-a95b": ModelRegistryEntry(
            key="qwen3.8-2.4t-a95b",
            family="text_llm",
            role="unsloth_heavy",
            display_name="Qwen 3.8 2.4T-A95B (Unsloth Studio, MoE) [TOMBSTONED]",
            unsloth_id="unsloth/Qwen3.8-2.4T-A95B-GGUF",
            mlx_id=None,
            upstream_id="Qwen/Qwen3.8-2.4T-A95B",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="UNSLOTH_API_KEY",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by gemini-4-carbon-aistudio / gemma-4-26b-a4b.",
        ),
        "deepseek-v4-pro": ModelRegistryEntry(
            key="deepseek-v4-pro",
            family="text_llm",
            role="unsloth_reasoning",
            display_name="DeepSeek V4 Pro (Unsloth Studio) [TOMBSTONED]",
            unsloth_id="unsloth/DeepSeek-V4-Pro-0813-GGUF",
            mlx_id=None,
            upstream_id="deepseek-ai/DeepSeek-V4-Pro-0813",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="UNSLOTH_API_KEY",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by gemini-4-carbon-aistudio / gemma-4-26b-a4b.",
        ),
        "deepseek-v4-flash": ModelRegistryEntry(
            key="deepseek-v4-flash",
            family="text_llm",
            role="unsloth_fast",
            display_name="DeepSeek V4 Flash (Unsloth Studio, local fast) [TOMBSTONED]",
            unsloth_id="unsloth/DeepSeek-V4-Flash-0731",
            mlx_id=None,
            upstream_id="deepseek-ai/DeepSeek-V4-Flash-0731",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="UNSLOTH_API_KEY",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by gemini-3.5-flash-lite / gemma-4-e4b.",
        ),
        "kimi-k2.7-code": ModelRegistryEntry(
            key="kimi-k2.7-code",
            family="text_llm",
            role="unsloth_coding",
            display_name="Kimi K2.7 Code (Unsloth Studio, coding) [TOMBSTONED]",
            unsloth_id="unsloth/Kimi-K2.7-Code-GGUF",
            mlx_id=None,
            upstream_id="moonshotai/Kimi-K2.7-Code",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="UNSLOTH_API_KEY",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by gemma-4-26b-a4b.",
        ),
        "kimi-k3": ModelRegistryEntry(
            key="kimi-k3",
            family="text_llm",
            role="unsloth_kimi",
            display_name="Kimi K3 (Unsloth Studio) [TOMBSTONED]",
            unsloth_id="unsloth/Kimi-K3-GGUF",
            mlx_id=None,
            upstream_id="moonshotai/Kimi-K3",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="UNSLOTH_API_KEY",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by gemma-4-26b-a4b.",
        ),
        "nemotron-3.5-lightning-30b-a3b": ModelRegistryEntry(
            key="nemotron-3.5-lightning-30b-a3b",
            family="text_llm",
            role="unsloth_nemotron",
            display_name="NVIDIA Nemotron 3.5 Lightning 30B-A3B (Unsloth Studio) [TOMBSTONED]",
            unsloth_id="unsloth/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF",
            mlx_id=None,
            upstream_id="nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="UNSLOTH_API_KEY",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by gemma-4-26b-a4b.",
        ),
        "muse-glimmer-30b": ModelRegistryEntry(
            key="muse-glimmer-30b",
            family="text_llm",
            role="unsloth_muse",
            display_name="Muse Glimmer 30B (Unsloth Studio, Meta) [TOMBSTONED]",
            unsloth_id="unsloth/Muse-Glimmer-30B-GGUF",
            mlx_id=None,
            upstream_id="meta-muse/Muse-Glimmer-30B",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="UNSLOTH_API_KEY",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by gemma-4-26b-a4b.",
        ),
        "minimax-m2.5": ModelRegistryEntry(
            key="minimax-m2.5",
            family="text_llm",
            role="unsloth_local_minimax",
            display_name="minimax M2.5 (Unsloth Studio, local) [TOMBSTONED]",
            unsloth_id="unsloth/MiniMax-M2.5-GGUF",
            mlx_id=None,
            upstream_id="MiniMaxAI/MiniMax-M2.5",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="UNSLOTH_API_KEY",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by gemma-4-26b-a4b.",
        ),
        "magistral-small-2509": ModelRegistryEntry(
            key="magistral-small-2509",
            family="text_llm",
            role="unsloth_magistral",
            display_name="Magistral Small 2509 (Unsloth Studio, reasoning) [TOMBSTONED]",
            unsloth_id="unsloth/Magistral-Small-2509-GGUF",
            mlx_id=None,
            upstream_id="mistralai/Magistral-Small-2509",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="UNSLOTH_API_KEY",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by gemma-4-26b-a4b.",
        ),
    }
    return entries


# 3. embedder — EmbeddingGemma 2 (default 768-d MRL multimodal) + BGE-M3 Celtic fallback
EMBEDDING_GEMMA_2_SPEC: dict[str, object] = {
    "id": "google/embeddinggemma-2",
    "dims": 768,
    "matryoshka_dims": (768, 512, 256, 128),
    "max_tokens": 8192,
    "dtype": "bfloat16",  # CRITICAL: fp16 overflows to NaN
    "modalities": ("text", "code", "image", "video", "audio"),
    "prompts": {"query": "SearchQuery", "document": "Document"},
}

TEANGA_VERNACULAR_MODELS: dict[str, dict[str, str]] = {
    "ga": {"udpipe": "irish-gaeilge", "tts": "facebook/mms-300m", "llm": "gemma-4-26b-a4b"},
    "gd": {"udpipe": "gla", "tts": "facebook/mms-300m", "llm": "gemma-4-26b-a4b"},
    "cy": {"udpipe": "cym", "tts": "facebook/mms-300m", "llm": "gemma-4-26b-a4b"},
    "gv": {"udpipe": "manx-cadhan", "tts": "mms-tts-manx", "llm": "gemma-4-26b-a4b"},
    "kw": {"udpipe": "cor-swff", "tts": "mms-tts-cornish", "llm": "gemma-4-26b-a4b"},
    "br": {"udpipe": "bre", "tts": "facebook/mms-300m", "llm": "gemma-4-26b-a4b"},
    "uls": {"udpipe": "en-ewt", "tts": "mms-tts-ulster-scots", "llm": "gemma-4-26b-a4b"},
}


def _embedder_entries() -> dict[str, ModelRegistryEntry]:
    return {
        "google/embeddinggemma-2": ModelRegistryEntry(
            key="google/embeddinggemma-2",
            family="embedder",
            role="default",
            display_name="EmbeddingGemma 2 (768-d MRL multimodal, canonical default)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="google/embeddinggemma-2",
            backend="sentence-transformers",
            available=True,
            litellm_alias="embedding-gemma-2",
            env_var="CIANFHOGHLAIM_EMBED_MODEL",
            notes=(
                "Canonical 768-d Matryoshka (768/512/256/128d) multimodal embedder "
                "(text, code, image, video, audio; 8K context; 100+ languages). "
                "MUST run in bfloat16 or float32 (fp16 causes NaN overflow). "
                "Use prompt_name='SearchQuery' / 'Document'."
            ),
        ),
        "BAAI/bge-m3": ModelRegistryEntry(
            key="BAAI/bge-m3",
            family="embedder",
            role="celtic_fallback",
            display_name="BGE-M3 (1024-d, multilingual/Celtic fallback)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="BAAI/bge-m3",
            backend="sentence-transformers",
            available=True,
            litellm_alias="embedding-bge-m3",
            env_var="CIANFHOGHLAIM_CELTIC_EMBED_MODEL",
            notes=(
                "1024-d multilingual fallback embedder retained for legacy Celtic "
                "LanceDB tables during transition to google/embeddinggemma-2."
            ),
        ),
        "BAAI/bge-large-en-v1.5": ModelRegistryEntry(
            key="BAAI/bge-large-en-v1.5",
            family="embedder",
            role="english_only",
            display_name="BGE-large-en-v1.5 (1024-d, English only)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="BAAI/bge-large-en-v1.5",
            backend="sentence-transformers",
            available=True,
            litellm_alias=None,
            env_var=None,
            notes=(
                "English-only embedder. Optional choice for English-only corpora. "
                "Listed in notebooks/10_biep_pipeline_lakehouse_semantic_01_search.py "
                "embedder dropdown."
            ),
        ),
        "all-MiniLM-L6-v2": ModelRegistryEntry(
            key="all-MiniLM-L6-v2",
            family="embedder",
            role="lightweight",
            display_name="MiniLM-L6-v2 (384-d, lightweight)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="sentence-transformers/all-MiniLM-L6-v2",
            backend="sentence-transformers",
            available=True,
            litellm_alias=None,
            env_var=None,
            notes=(
                "Lightweight 384-d embedder. Faster inference than BGE-M3. "
                "Listed in notebooks/16_speedrun_mmo_01_mission_control.py "
                "embedder dropdown."
            ),
        ),
        # ── v6 (Unsloth v5 integration) — 2 new embedder entries (2026-08-21) ──
        "qwen3-embedding-4b": ModelRegistryEntry(
            key="qwen3-embedding-4b",
            family="embedder",
            role="unsloth_emb_qwen",
            display_name="Qwen 3 Embedding 4B (Unsloth Studio) [TOMBSTONED]",
            unsloth_id="unsloth/Qwen3-Embedding-4B-unsloth-bnb-4bit",
            mlx_id=None,
            upstream_id="Qwen/Qwen3-Embedding-4B",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="UNSLOTH_API_KEY",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by embeddinggemma-300m / gemini-embedding-2-preview.",
        ),
        "embeddinggemma-300m": ModelRegistryEntry(
            key="embeddinggemma-300m",
            family="embedder",
            role="unsloth_emb_gemma",
            display_name="EmbeddingGemma 300M (Unsloth Studio)",
            unsloth_id="unsloth/EmbeddingGemma-300M",
            mlx_id=None,
            upstream_id="google/embeddinggemma-300m",
            backend="unsloth",
            available=True,
            litellm_alias="local/unsloth/embeddinggemma-300m",
            env_var="UNSLOTH_API_KEY",
            notes=(
                "EmbeddingGemma 300M (Google, 2026-08). Lightweight "
                "embedder. Served via unsloth-serve."
            ),
        ),
        "gemini-embedding-2-preview": ModelRegistryEntry(
            key="gemini-embedding-2-preview",
            family="embedder",
            role="embedder_gemini",
            display_name="Gemini Embedding 2 Preview (AI Studio, All Profiles)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="gemini-embedding-2-preview",
            backend="aistudio",
            available=True,
            litellm_alias="gemini/gemini-embedding-2-preview",
            env_var="GEMINI_API_KEY",
            profile="both",
            notes=(
                "Tier 1 Google AI Ultra hosted embeddings across all profiles."
            ),
            capabilities=("embed",),
        ),
    }


# 4. rerank — the 3 rerank providers
def _rerank_entries() -> dict[str, ModelRegistryEntry]:
    return {
        "jina-reranker-v2-base-multilingual": ModelRegistryEntry(
            key="jina-reranker-v2-base-multilingual",
            family="rerank",
            role="default",
            display_name="Jina Reranker v2 (multilingual)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="jinaai/jina-reranker-v2-base-multilingual",
            backend="jina",
            available=True,
            litellm_alias=None,
            env_var="RERANK_PROVIDER",
            notes=(
                "Canonical rerank provider (default). Configurable via "
                "RERANK_PROVIDER env var (jina | cohere | aliyun)."
            ),
        ),
        "rerank-v3.5": ModelRegistryEntry(
            key="rerank-v3.5",
            family="rerank",
            role="cohere",
            display_name="Cohere Rerank v3.5",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="cohere/rerank-v3.5",
            backend="cohere",
            available=True,
            litellm_alias=None,
            env_var="RERANK_PROVIDER",
            notes="Cohere rerank provider (alternative to Jina).",
        ),
        "gte-rerank-v2": ModelRegistryEntry(
            key="gte-rerank-v2",
            family="rerank",
            role="aliyun",
            display_name="Aliyun GTE Rerank v2",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="Alibaba-NLP/gte-rerank-v2",
            backend="aliyun",
            available=True,
            litellm_alias=None,
            env_var="RERANK_PROVIDER",
            notes="Aliyun GTE rerank provider (alternative to Jina).",
        ),
    }


# 5. image_gen — local image-gen & deterministic scientific SVG+PNG models (:8890)
def _image_gen_entries() -> dict[str, ModelRegistryEntry]:
    return {
        "local/image/svg-diagram-bilingual": ModelRegistryEntry(
            key="local/image/svg-diagram-bilingual",
            family="image_gen",
            role="svg_diagram",
            display_name="Bilingual SVG + PNG Scientific & Syllabus Diagram Renderer",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="cianfhoghlaim/svg-diagram-bilingual",
            backend="local",
            available=True,
            litellm_alias="local/image/svg-diagram-bilingual",
            env_var="LOCAL_IMAGE_GEN_BASE_URL",
            capabilities=("image_gen", "diagram", "svg", "bilingual"),
            notes=(
                "Deterministic bilingual (EN + Celtic) SVG + high-DPI PNG scientific "
                "apparatus, CS Hickman infographic & Maths visual renderer served via "
                "LOCAL_IMAGE_GEN_BASE_URL (http://localhost:8890/v1) with in-process fallback."
            ),
        ),
        "local/image/flux2-dev": ModelRegistryEntry(
            key="local/image/flux2-dev",
            family="image_gen",
            role="flux",
            display_name="Flux2-Dev (local image gen :8890)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="black-forest-labs/FLUX.2-dev",
            backend="local",
            available=True,
            litellm_alias="local/image/flux2-dev",
            env_var="LOCAL_IMAGE_GEN_BASE_URL",
            capabilities=("image_gen",),
            notes=(
                "Flux2-Dev local GGUF / Metal image generation served via "
                "LOCAL_IMAGE_GEN_BASE_URL (http://localhost:8890/v1)."
            ),
        ),
        "local/image/z-image-turbo": ModelRegistryEntry(
            key="local/image/z-image-turbo",
            family="image_gen",
            role="z_image",
            display_name="Z-Image-Turbo (local image gen :8890)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="stabilityai/z-image-turbo",
            backend="local",
            available=True,
            litellm_alias="local/image/z-image-turbo",
            env_var="LOCAL_IMAGE_GEN_BASE_URL",
            capabilities=("image_gen",),
            notes=(
                "Z-Image-Turbo fast local image generation served via "
                "LOCAL_IMAGE_GEN_BASE_URL (http://localhost:8890/v1)."
            ),
        ),
        "local/image/qwen-image": ModelRegistryEntry(
            key="local/image/qwen-image",
            family="image_gen",
            role="qwen",
            display_name="Qwen-Image (local image gen) [TOMBSTONED]",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="Qwen/Qwen-Image",
            backend="local",
            available=False,
            litellm_alias=None,
            env_var=None,
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by local/image/diffusiongemma-26b-a4b / flux2-dev.",
        ),
        "local/image/sdxl": ModelRegistryEntry(
            key="local/image/sdxl",
            family="image_gen",
            role="sdxl",
            display_name="SDXL (local image gen :8890)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="stabilityai/stable-diffusion-xl-base-1.0",
            backend="local",
            available=True,
            litellm_alias="local/image/sdxl",
            env_var="LOCAL_IMAGE_GEN_BASE_URL",
            capabilities=("image_gen",),
            notes=(
                "SDXL local image generation (legacy) served via "
                "LOCAL_IMAGE_GEN_BASE_URL (http://localhost:8890/v1)."
            ),
        ),
        "local/image/fibo": ModelRegistryEntry(
            key="local/image/fibo",
            family="image_gen",
            role="fibo",
            display_name="FIBO (local educational diagram gen :8890)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="fibonet/fibo",
            backend="local",
            available=True,
            litellm_alias="local/image/fibo",
            env_var="LOCAL_IMAGE_GEN_BASE_URL",
            capabilities=("image_gen", "diagram"),
            notes=(
                "FIBO educational diagram & texture generation served via "
                "LOCAL_IMAGE_GEN_BASE_URL (http://localhost:8890/v1)."
            ),
        ),
        # ── v6 (Unsloth v5 integration) — local image server on :8890 ──
        "local/image/diffusiongemma-26b-a4b": ModelRegistryEntry(
            key="local/image/diffusiongemma-26b-a4b",
            family="image_gen",
            role="unsloth_diffusion",
            display_name="DiffusionGemma 26B-A4B (Local Image Server :8890)",
            unsloth_id="unsloth/diffusiongemma-26B-A4B-it-GGUF",
            mlx_id=None,
            upstream_id="google/diffusiongemma-26B-A4B-it",
            backend="local",
            available=True,
            litellm_alias="local/image/diffusiongemma-26b-a4b",
            env_var="LOCAL_IMAGE_GEN_BASE_URL",
            capabilities=("image_gen", "bilingual"),
            notes=(
                "DiffusionGemma 26B-A4B MoE bilingual EN/GA asset generation served via "
                "LOCAL_IMAGE_GEN_BASE_URL (http://localhost:8890/v1)."
            ),
        ),
        "local/image/qwen-image-2512": ModelRegistryEntry(
            key="local/image/qwen-image-2512",
            family="image_gen",
            role="unsloth_qwen_image",
            display_name="Qwen-Image 2512 (Unsloth Studio) [TOMBSTONED]",
            unsloth_id="unsloth/Qwen-Image-2512-GGUF",
            mlx_id=None,
            upstream_id="Qwen/Qwen-Image-2512",
            backend="unsloth",
            available=False,
            litellm_alias=None,
            env_var="LOCAL_IMAGE_GEN_BASE_URL",
            profile="dev",
            notes="TOMBSTONED 2026-12-08: replaced by local/image/diffusiongemma-26b-a4b on LOCAL_IMAGE_GEN_BASE_URL (http://localhost:8890/v1).",
        ),
    }


# 6. voice — the 5 voice/ASR/TTS models
def _voice_entries() -> dict[str, ModelRegistryEntry]:
    return {
        "whisper-large": ModelRegistryEntry(
            key="whisper-large",
            family="voice",
            role="asr",
            display_name="Whisper Large (ASR, multilingual)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="openai/whisper-large-v3",
            backend="transformers",
            available=True,
            litellm_alias=None,
            env_var=None,
            notes="Whisper Large ASR for English + 99 langs.",
        ),
        "whisper-large-v3": ModelRegistryEntry(
            key="whisper-large-v3",
            family="voice",
            role="asr_local_vault",
            display_name="Whisper Large v3 (local zero-egress ASR)",
            unsloth_id=None,
            mlx_id="mlx-community/whisper-large-v3-mlx",
            upstream_id="openai/whisper-large-v3",
            backend="local",
            available=True,
            litellm_alias=None,
            env_var=None,
            notes=(
                "Strictly local zero-egress ASR for private vault media "
                "(meaisinfhoghlaim/speech/local_vault_asr.py)."
            ),
            capabilities=("asr", "local", "zero_egress"),
        ),
        "whisperx": ModelRegistryEntry(
            key="whisperx",
            family="voice",
            role="asr_aligner",
            display_name="WhisperX (local forced alignment)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="m-bain/whisperX",
            backend="local",
            available=True,
            litellm_alias=None,
            env_var=None,
            notes=(
                "Local word-level forced aligner paired with Whisper Large v3 "
                "(meaisinfhoghlaim/speech/local_vault_asr.py)."
            ),
            capabilities=("alignment", "local", "zero_egress"),
        ),
        "wav2vec2-irish": ModelRegistryEntry(
            key="wav2vec2-irish",
            family="voice",
            role="asr_irish",
            display_name="wav2vec2-Irish (ASR, ga)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="cianchek/wav2vec2-large-xlsr-irish",
            backend="transformers",
            available=True,
            litellm_alias=None,
            env_var=None,
            languages=["ga"],
            notes="wav2vec2-Irish ASR specialist (Celtic-language path).",
        ),
        "chatterbox": ModelRegistryEntry(
            key="chatterbox",
            family="voice",
            role="tts",
            display_name="Chatterbox (TTS)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="ResembleAI/chatterbox",
            backend="local",
            available=True,
            litellm_alias=None,
            env_var=None,
            notes=(
                "Chatterbox TTS. Default for Irish + English voice synthesis. "
                "Used by agents/api/_cianfhoghlaim_api/services/chatterbox.py."
            ),
        ),
        "aba-tts": ModelRegistryEntry(
            key="aba-tts",
            family="voice",
            role="tts_irish",
            display_name="ABA-TTS (Irish TTS)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="cianchek/aba-tts",
            backend="local",
            available=True,
            litellm_alias=None,
            env_var=None,
            languages=["ga"],
            notes="ABA-TTS specialist for high-quality Irish TTS.",
        ),
        "ResembleAI/chatterbox": ModelRegistryEntry(
            key="ResembleAI/chatterbox",
            family="voice",
            role="tts_legacy",
            display_name="Chatterbox (legacy full path)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="ResembleAI/chatterbox",
            backend="local",
            available=True,
            litellm_alias=None,
            env_var=None,
            notes=(
                "DEPRECATED 2026-08-15: legacy full-path HF ID. Migrated "
                "consumers to the short key `chatterbox`."
            ),
        ),
        # ── v6 (Unsloth v5 integration) — 2 new voice entries (2026-08-21) ──
        "orpheus-tts-3b": ModelRegistryEntry(
            key="orpheus-tts-3b",
            family="voice",
            role="unsloth_tts",
            display_name="Orpheus TTS 3B (Unsloth Studio)",
            unsloth_id="unsloth/orpheus-3b-0.1-ft-unsloth-bnb-4bit",
            mlx_id=None,
            upstream_id="canopyai/orpheus-3b-0.1-ft",
            backend="unsloth",
            available=True,
            litellm_alias="local/unsloth/orpheus-3b-0.1-ft",
            env_var="UNSLOTH_API_KEY",
            notes=(
                "Orpheus TTS 3B (canopyai, 2026). Served via unsloth-serve. "
                "Open-source TTS alternative to Chatterbox."
            ),
        ),
        "sesame-csm-1b": ModelRegistryEntry(
            key="sesame-csm-1b",
            family="voice",
            role="unsloth_tts_csm",
            display_name="Sesame CSM 1B (Unsloth Studio)",
            unsloth_id="unsloth/Sesame-CSM-1B",
            mlx_id=None,
            upstream_id="sesame/csm-1b",
            backend="unsloth",
            available=True,
            litellm_alias="local/unsloth/sesame-csm-1b",
            env_var="UNSLOTH_API_KEY",
            notes=(
                "Sesame CSM 1B (sesame, 2026). Served via unsloth-serve. "
                "Conversational Speech Model."
            ),
        ),
    }


# 7. translation — the 3 translation models
def _translation_entries() -> dict[str, ModelRegistryEntry]:
    return {
        "opus-mt": ModelRegistryEntry(
            key="opus-mt",
            family="translation",
            role="default",
            display_name="Helsinki-NLP/OPUS-MT (per-pair template)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="Helsinki-NLP/opus-mt-{src}-{tgt}",
            backend="transformers",
            available=True,
            litellm_alias=None,
            env_var=None,
            notes=(
                "Per-language-pair translation template. Interpolates "
                "src + tgt into the model ID at runtime."
            ),
        ),
        "m2m100": ModelRegistryEntry(
            key="m2m100",
            family="translation",
            role="multilingual",
            display_name="M2M-100 (multilingual)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="facebook/m2m100_418M",
            backend="transformers",
            available=True,
            litellm_alias=None,
            env_var=None,
            notes="M2M-100 multilingual translation.",
        ),
        "nllb": ModelRegistryEntry(
            key="nllb",
            family="translation",
            role="strong_multilingual",
            display_name="NLLB-200 (strong multilingual)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="facebook/nllb-200-distilled-600M",
            backend="transformers",
            available=True,
            litellm_alias=None,
            env_var=None,
            notes="NLLB-200 distilled multilingual translation (strong).",
        ),
    }


def _decision_system1_entries() -> dict[str, ModelRegistryEntry]:
    """System-1 non-generative decision classifiers (Zone-A cloud & Zone-B local)."""
    return {
        "jev-1.16.0": ModelRegistryEntry(
            key="jev-1.16.0",
            family="decision_system1",
            role="primary",
            display_name="TypeSafe AI Jev 1.16.0 (LTSafe)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="typesafe/jev-1.16.0",
            backend="TYPESAFE_API",
            available=True,
            litellm_alias=None,
            env_var="TYPESAFE_API_KEY",
            profile="both",
            capabilities=("noul", "choice", "score", "box", "vision_png_jpeg"),
            notes=(
                "Zone-A public ONLY (US servers; EU/APAC Jan 2027). LTSafe 24-month "
                "lifespan thru Dec 16 2028. $0.021/1M input promo thru Dec 31 2026 UTC, "
                "then $0.042/1M (free output). Pin in querio_jev via SET jev_model."
            ),
        ),
        "gemini-decision-2": ModelRegistryEntry(
            key="gemini-decision-2",
            family="decision_system1",
            role="multimodal",
            display_name="Google Gemini Decision 2 (v1beta)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="gemini-decision-2",
            backend="GEMINI_DECISIONS_V2",
            available=True,
            litellm_alias=None,
            env_var="GEMINI_DECISIONS_MODEL",
            profile="both",
            capabilities=("noul", "choice", "score", "native_pdf", "image", "audio", "video"),
            notes=(
                "Zone-A public ONLY (use paid tier; free tier logs prompts). "
                "$0.10/1M input, 0 output, 262,144 ctx, up to 1,000 q/call. "
                "AA Decision Index 79.0 (+13 pts over v1)."
            ),
        ),
        "pplx-decider-flash-v1.3": ModelRegistryEntry(
            key="pplx-decider-flash-v1.3",
            family="decision_system1",
            role="zone_b_default",
            display_name="Perplexity pplx-decider-flash-v1.3 (4B, Apache-2.0)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="perplexity-ai/pplx-decider-flash-v1.3",
            backend="LOCAL_SYSTEMONE",
            available=True,
            litellm_alias=None,
            env_var="LOCAL_SYSTEM1_URL",
            profile="both",
            capabilities=("noul", "choice", "score", "locate", "image"),
            notes=(
                "Zone-B default local /v1/systemone server via Ollama v1 (M4 Max) or "
                "Colab CUDA (~8.5 GiB BF16). 86.5% 8-lang vendor benchmark. "
                "RUNTIME NOTE: pplx-decider-v1.3 uses non-causal (bidirectional) "
                "full-attention layers; do NOT run its community GGUF on stock causal "
                "llama-server (requires pplx-decider-v4-macaq branch, Python pplx_decider, "
                "or Ollama native wrapper)."
            ),
        ),
        "pplx-decider-v1.3-27b": ModelRegistryEntry(
            key="pplx-decider-v1.3-27b",
            family="decision_system1",
            role="colab_heavy",
            display_name="Perplexity pplx-decider-v1.3 (27B, Apache-2.0)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="perplexity-ai/pplx-decider-v1.3",
            backend="CUDA_SYSTEMONE",
            available=True,
            litellm_alias=None,
            env_var="LOCAL_SYSTEM1_URL",
            profile="both",
            capabilities=("noul", "choice", "score", "locate", "image"),
            notes="Colab CUDA GPU (~49 GiB BF16). 88.16% 8-lang vendor benchmark; 0.27% flip rate.",
        ),
        "clef-flash-9b": ModelRegistryEntry(
            key="clef-flash-9b",
            family="decision_system1",
            role="cloudflare_flash",
            display_name="Cloudflare Clef-flash (9B, Apache-2.0)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="Cloudflare/clef-flash",
            backend="CUDA_SYSTEMONE",
            available=True,
            litellm_alias=None,
            env_var=None,
            profile="both",
            capabilities=("noul", "choice", "score", "image", "video"),
            notes="Colab CUDA GPU (~18 GB BF16; Qwen3.5 DeltaNet lacks PyTorch MPS).",
        ),
        "clef-27b": ModelRegistryEntry(
            key="clef-27b",
            family="decision_system1",
            role="cloudflare_heavy",
            display_name="Cloudflare Clef (27B, Apache-2.0)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="Cloudflare/clef",
            backend="CUDA_SYSTEMONE",
            available=True,
            litellm_alias=None,
            env_var=None,
            profile="both",
            capabilities=("noul", "choice", "score", "image", "video"),
            notes="Colab CUDA GPU (~55 GB BF16). 83.1% Raindrop.",
        ),
        "kev-4b-mlx": ModelRegistryEntry(
            key="kev-4b-mlx",
            family="decision_system1",
            role="apple_silicon_mlx",
            display_name="Kev-4B MLX (Apache-2.0, text-only EN)",
            unsloth_id=None,
            mlx_id="jaredpalmer/kev-4b",
            upstream_id="jaredpalmer/kev",
            backend="MLX",
            available=True,
            litellm_alias=None,
            env_var="LOCAL_SYSTEM1_URL",
            languages=["en"],
            profile="both",
            capabilities=("noul", "choice", "score"),
            notes=(
                "Native Zone-B M4 Max (~10 GB MLX). Text/JSON ONLY (no images). "
                "Non-English out-of-scope until fine-tuned on Celtic data."
            ),
        ),
        "kev-4b-gguf": ModelRegistryEntry(
            key="kev-4b-gguf",
            family="decision_system1",
            role="arm1_cpu_gguf",
            display_name="Kev-4B GGUF (Q4_K_M, stock llama-server /v1/systemone)",
            unsloth_id="ggml-org/Kev-4B-GGUF",
            mlx_id=None,
            upstream_id="ggml-org/Kev-4B-GGUF",
            backend="LLAMA_CPP_SYSTEMONE",
            available=True,
            litellm_alias=None,
            env_var="LOCAL_SYSTEM1_URL",
            languages=["en"],
            profile="both",
            capabilities=("noul", "choice", "score"),
            notes=(
                "Tier-A tiny native /v1/systemone GGUF (~2.5 GB Q4_K_M) for arm1-oci CPU "
                "and localhost:8892. Text/JSON ONLY, English out-of-box."
            ),
        ),
        "kev-27b-artemis-gguf": ModelRegistryEntry(
            key="kev-27b-artemis-gguf",
            family="decision_system1",
            role="artemis_gguf",
            display_name="Kev-27B Artemis GGUF (IQ4_XS, stock llama-server /v1/systemone)",
            unsloth_id="turintech/Kev-27B-Artemis-GGUF:IQ4_XS",
            mlx_id=None,
            upstream_id="turintech/Kev-27B-Artemis-GGUF",
            backend="LLAMA_CPP_SYSTEMONE",
            available=True,
            litellm_alias=None,
            env_var="LOCAL_SYSTEM1_URL",
            languages=["en"],
            profile="both",
            capabilities=("noul", "choice", "score"),
            notes=(
                "Tier-B M4 Max Metal GGUF (~13.9 GB IQ4_XS) on localhost:8893. "
                "Stock llama-server /v1/systemone. Text/JSON ONLY, English out-of-box."
            ),
        ),
        "gemma-4-e4b-logprob-decider": ModelRegistryEntry(
            key="gemma-4-e4b-logprob-decider",
            family="decision_system1",
            role="logprob_fallback",
            display_name="Gemma 4 E4B Logprob Decider (Zero-Extra-Download Fallback)",
            unsloth_id="unsloth/gemma-4-E4B-it-GGUF:UD-Q4_K_XL",
            mlx_id=None,
            upstream_id="google/gemma-4-E4B-it",
            backend="UNSLOTH_LOGPROBS",
            available=True,
            litellm_alias="local/system1/gemma-4-e4b-logprobs",
            env_var="UNSLOTH_BASE_URL",
            profile="both",
            capabilities=("noul", "choice", "score", "vision_mmproj"),
            notes=(
                "Tier-C zero-extra-download fallback on Unsloth Studio (:8888/v1) using "
                "already-cached Gemma 4 E4B + mmproj-F16 with GBNF/JSON grammar and "
                "n_probs/top_logprobs softmax scoring. Strongest local Celtic 262k vocab."
            ),
        ),
        "laya-multilingual-322m": ModelRegistryEntry(
            key="laya-multilingual-322m",
            family="decision_system1",
            role="edge_finetuned",
            display_name="Convai Laya Multilingual (322M mmBERT MLX, Apache-2.0)",
            unsloth_id=None,
            mlx_id="convai/laya-multilingual",
            upstream_id="convai/laya-multilingual",
            backend="MLX",
            available=True,
            litellm_alias=None,
            env_var=None,
            profile="both",
            capabilities=("noul", "choice", "score"),
            notes=(
                "Zone-B inline dlt / M4 Max (687.6 MiB RAM, 7.4-13.4 ms). "
                "MUST fine-tune and refit T_lang (zero-shot base ECE is 0.466)."
            ),
        ),
        "gliner2.5-multi-decide": ModelRegistryEntry(
            key="gliner2.5-multi-decide",
            family="decision_system1",
            role="cpu_guardrail",
            display_name="Fastino GLiNER2.5-multi-Decide (Apache-2.0)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="fastino/GLiNER2.5-multi-Decide",
            backend="TRANSFORMERS",
            available=True,
            litellm_alias=None,
            env_var=None,
            profile="both",
            capabilities=("choice", "ner", "constraints"),
            notes="Zone-B CPU / dlt guardrail for joint classification + span extraction.",
        ),
        # Deprecated / offline tombstones (available=False)
        "von-395m": ModelRegistryEntry(
            key="von-395m",
            family="decision_system1",
            role="legacy_deprecated",
            display_name="Von 395M (UNMAINTAINED / English-only)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="wfzyx/von",
            backend="TRANSFORMERS",
            available=False,
            languages=["en"],
            notes="Tombstoned: unmaintained upstream and strictly English-only.",
        ),
        "alibaba-decision-model-preview": ModelRegistryEntry(
            key="alibaba-decision-model-preview",
            family="decision_system1",
            role="legacy_offline",
            display_name="Alibaba decision-model-preview (OFFLINE Dec 14 2026)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="alibaba/decision-model-preview",
            backend="REMOTE_API",
            available=False,
            notes="Tombstoned: taken offline by Alibaba Model Studio on Dec 14 2026.",
        ),
        "gemini-decision-1": ModelRegistryEntry(
            key="gemini-decision-1",
            family="decision_system1",
            role="legacy_v1",
            display_name="Google Gemini Decision 1 (Superseded by v2)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="gemini-decision-1",
            backend="GEMINI_DECISIONS_V1",
            available=False,
            notes="Tombstoned: superseded by gemini-decision-2 (+13 pts AA Decision Index).",
        ),
    }


def _tabular_fm_entries() -> dict[str, ModelRegistryEntry]:
    """Tabular foundation models paired with System-1 semantic probability columns."""
    return {
        "tabpfn-v2": ModelRegistryEntry(
            key="tabpfn-v2",
            family="tabular_fm",
            role="default",
            display_name="Prior Labs TabPFN v2 (Commercial-Free)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="Prior-Labs/TabPFN-v2",
            backend="PYTORCH",
            available=True,
            litellm_alias=None,
            env_var=None,
            profile="both",
            capabilities=("tabular_icl", "classification", "regression"),
            notes="Commercial-free weights (<=10k rows, <=500 cols). Pair with Split Conformal Prediction.",
        ),
        "tabpfn-3.5": ModelRegistryEntry(
            key="tabpfn-3.5",
            family="tabular_fm",
            role="research",
            display_name="Prior Labs TabPFN-3.5 (Non-Commercial Research Only)",
            unsloth_id=None,
            mlx_id=None,
            upstream_id="Prior-Labs/TabPFN-3.5",
            backend="PYTORCH",
            available=True,
            litellm_alias=None,
            env_var=None,
            profile="both",
            capabilities=("tabular_icl", "classification", "regression"),
            notes=(
                "NON-COMMERCIAL RESEARCH ONLY (MSc in AI scope). Up to 1M rows, 6k-20k cols. "
                "Use tabpfn-v2 or TabICL v2 for commercial deployments."
            ),
        ),
    }


# ─── The unified registry ──────────────────────────────────────────────────


class _ModelRegistry:
    """The unified model registry.

    Holds all 9 model families keyed by ``ModelRegistryEntry.key``.
    Provides the canonical `resolve(family, role)` + `filter(family)` API.
    """

    def __init__(self) -> None:
        self._entries: dict[str, ModelRegistryEntry] = {}
        # Populate from each family's contribution
        for fam in (
            _ocr_vision_entries(),
            _text_llm_entries(),
            _embedder_entries(),
            _rerank_entries(),
            _image_gen_entries(),
            _voice_entries(),
            _translation_entries(),
            _decision_system1_entries(),
            _tabular_fm_entries(),
        ):
            self._entries.update(fam)
        self._warn_on_duplicate_roles()

    def _warn_on_duplicate_roles(self) -> None:
        """Log a warning for any (family, role) claimed by >1 entry.

        `resolve()` is a first-match linear scan over insertion order, so a
        silent duplicate makes one entry permanently unreachable via
        `resolve()` (it's still reachable by key). This doesn't raise —
        some duplication may be intentional (e.g. a deprecated entry kept
        for `filter()` visibility) — but it makes the collision visible
        instead of a mystery, unlike the `strong` role duplicate found
        2026-08-07 (qwen3.6-27b-mtp vs. gemini-2.5-pro) that shadowed
        gemini-2.5-pro from every `resolve("text_llm", "strong")` caller
        with no warning at all.
        """
        import logging

        seen: dict[tuple[str, str], str] = {}
        for entry in self._entries.values():
            if not entry.available or entry.family == "ocr_vision":
                continue
            fr = (entry.family, entry.role)
            if fr in seen:
                logging.getLogger(__name__).warning(
                    "model_registry_duplicate_role",
                    extra={
                        "family": entry.family,
                        "role": entry.role,
                        "shadowed_key": seen[fr],
                        "winning_key": entry.key,
                    },
                )
            else:
                seen[fr] = entry.key

    # ── Iteration / inspection ──

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self):
        return iter(self._entries.values())

    def _resolve_key(self, key: str) -> str:
        """Resolve an exact key or fall back to case-insensitive lookup (e.g. gemma-4-12B ↔ gemma-4-12b)."""
        if key in self._entries:
            return key
        key_lower = key.lower()
        for existing in self._entries:
            if existing.lower() == key_lower:
                return existing
        return key

    def __contains__(self, key: str) -> bool:
        return self._resolve_key(key) in self._entries

    def __getitem__(self, key: str) -> ModelRegistryEntry:
        return self._entries[self._resolve_key(key)]

    def get(self, key: str, default: Any = None) -> ModelRegistryEntry | None:
        return self._entries.get(self._resolve_key(key), default)

    def entries(self) -> list[ModelRegistryEntry]:
        """Return all entries as a list."""
        return list(self._entries.values())

    def keys(self) -> Iterable[str]:
        return self._entries.keys()

    def values(self) -> Iterable[ModelRegistryEntry]:
        return self._entries.values()

    def items(self):
        return self._entries.items()

    # ── Family/role queries ──

    def filter(
        self,
        family: ModelFamily | None = None,
        *,
        role: str | None = None,
        available: bool | None = None,
        profile: ModelProfile | None = None,
    ) -> list[ModelRegistryEntry]:
        """Filter entries by family + role + availability + profile.

        The ``profile`` filter gates entries by the
        :data:`ModelProfile` enum (`hackathon` | `dev` | `both`).
        Reads the active ``MODEL_PROFILE`` env var when ``profile``
        is ``None`` (the canonical case for the BIEP chokepoint).

        Examples:
            MODEL_REGISTRY.filter(family="embedder")
            MODEL_REGISTRY.filter(family="text_llm", role="strong")
            MODEL_REGISTRY.filter(family="ocr_vision", available=True)
            MODEL_REGISTRY.filter(profile="hackathon")
        """
        if profile is None:
            profile = os.environ.get("MODEL_PROFILE", "ultra")
        results: list[ModelRegistryEntry] = []
        for entry in self._entries.values():
            if family is not None and entry.family != family:
                continue
            if role is not None and entry.role != role:
                continue
            if available is not None and entry.available != available:
                continue
            if entry.profile != "both" and entry.profile != profile:
                continue
            results.append(entry)
        return sorted(results, key=lambda e: (e.family, e.role, e.key))

    _CANONICAL_ROLE_ALIASES: ClassVar[dict[tuple[str, str], str]] = {
        ("text_llm", "default"): "gemini-4-neon-aistudio",
        ("text_llm", "strong"): "gemini-4-carbon-aistudio",
        ("text_llm", "reasoning"): "gemini-4-carbon-aistudio",
        ("text_llm", "long_context"): "gemini-4-carbon-aistudio",
        ("text_llm", "multimodal"): "gemini-4-neon-aistudio",
        ("text_llm", "fast"): "gemini-4-hydrogen-aistudio",
        ("text_llm", "lite"): "gemini-4-hydrogen-aistudio",
        ("image_gen", "default"): "local/image/flux2-dev",
        ("ocr_vision", "tier1_heavy"): "gemma-4-26b-a4b-vision",
        ("ocr_vision", "diagram"): "molmo2-8b",
        ("ocr_vision", "gemma4_vision"): "gemma-4-26b-a4b-vision",
        ("ocr_vision", "qwen3_vl_default"): "gemma-4-26B-A4B",
    }

    _LEGACY_ROLE_REDIRECTS: ClassVar[dict[tuple[str, str], str]] = {
        ("text_llm", "kimi"): "gemini-3.5-flash-aistudio",
        ("text_llm", "glm"): "gemini-3.5-flash-aistudio",
        ("text_llm", "legacy_m2"): "gemini-3.5-flash-aistudio",
        ("text_llm", "mimo"): "gemini-3.5-flash-aistudio",
        ("text_llm", "legacy_deepseek"): "gemini-3.5-flash-lite",
        ("text_llm", "legacy_minimax"): "gemini-3.5-flash-aistudio",
        ("text_llm", "token_plan_primary"): "gemma-4-26b-a4b",
        ("text_llm", "token_plan_coding"): "gemma-4-e4b",
        ("text_llm", "legacy_qwen_strong"): "gemini-4-carbon-aistudio",
        ("text_llm", "legacy_claude_long_context"): "gemini-4-carbon-aistudio",
        ("text_llm", "legacy_gpt4o_fast"): "gemini-3.5-flash-lite",
        ("text_llm", "hackathon_primary"): "gemini-3.5-flash-aistudio",
        ("text_llm", "hackathon_fallback_1"): "gemma-4-e4b",
        ("text_llm", "unsloth_fallback"): "gemma-4-26b-a4b",
        ("text_llm", "unsloth_heavy"): "gemini-4-carbon-aistudio",
        ("text_llm", "unsloth_reasoning"): "gemini-4-carbon-aistudio",
        ("text_llm", "unsloth_fast"): "gemma-4-e4b",
        ("text_llm", "unsloth_coding"): "gemma-4-26b-a4b",
        ("text_llm", "unsloth_kimi"): "gemma-4-26b-a4b",
        ("text_llm", "unsloth_nemotron"): "gemma-4-26b-a4b",
        ("text_llm", "unsloth_muse"): "gemma-4-26b-a4b",
        ("text_llm", "unsloth_local_minimax"): "gemma-4-26b-a4b",
        ("text_llm", "unsloth_magistral"): "gemma-4-26b-a4b",
        ("embedder", "unsloth_emb_qwen"): "embeddinggemma-300m",
        ("image_gen", "qwen"): "local/image/diffusiongemma-26b-a4b",
        ("image_gen", "unsloth_qwen_image"): "local/image/diffusiongemma-26b-a4b",
        ("text_llm", "irish_legacy"): "uccix-mistral-24b",
        ("ocr_vision", "legacy"): "gemma-4-26B-A4B",
    }

    def resolve(
        self,
        family: ModelFamily,
        role: str,
        *,
        language: str | None = None,
    ) -> str:
        """Resolve a single active (`available=True`) model key for (family, role).

        NEVER resolves to an entry with ``available=False``.
        """
        # First try: language-specialized active match
        if language is not None:
            for entry in self._entries.values():
                if (
                    entry.available
                    and entry.family == family
                    and entry.role == role
                    and entry.languages is not None
                    and language in entry.languages
                ):
                    return entry.key

        # Canonical Google AI Ultra & Gemma 4 role mappings
        alias_target = self._CANONICAL_ROLE_ALIASES.get((family, role))
        if alias_target is not None:
            target_entry = self._entries.get(alias_target)
            if target_entry is not None and target_entry.available:
                return target_entry.key

        # Second try: language-agnostic active match
        for entry in self._entries.values():
            if (
                entry.available
                and entry.family == family
                and entry.role == role
                and (entry.languages is None or language is None)
            ):
                return entry.key

        # Third try: redirect deprecated/tombstoned legacy roles to active replacements
        redirect_target = self._LEGACY_ROLE_REDIRECTS.get((family, role))
        if redirect_target is not None:
            target_entry = self._entries.get(redirect_target)
            if target_entry is not None and target_entry.available:
                return target_entry.key

        raise KeyError(
            f"No active entry in MODEL_REGISTRY matches (family={family!r}, "
            f"role={role!r}, language={language!r}). Available roles "
            f"for family={family!r}: "
            f"{sorted({e.role for e in self.filter(family=family, available=True)})}"
        )

    # ── Pretty-printing for the control-panel notebook + CLI ──

    def summary(self) -> dict[str, Any]:
        """Return a summary dict for dashboards (by-family counts)."""
        counts: dict[str, int] = {}
        for entry in self._entries.values():
            counts[entry.family] = counts.get(entry.family, 0) + 1
        return {
            "total": len(self._entries),
            "by_family": counts,
            "available": sum(1 for e in self._entries.values() if e.available),
            "deprecated": sum(1 for e in self._entries.values() if not e.available),
        }


# ─── Singleton + module-level API ──────────────────────────────────────────

MODEL_REGISTRY = _ModelRegistry()


# Module-level helpers (so consumers can do `model_for(...)` rather than
# `MODEL_REGISTRY.resolve(...)`).
def model_for(
    family: ModelFamily,
    role: str,
    *,
    language: str | None = None,
) -> str:
    """Resolve a single model key for the given (family, role).

    Convenience wrapper around ``MODEL_REGISTRY.resolve(...)``.
    Returns the canonical model key as a string.
    """
    return MODEL_REGISTRY.resolve(family, role, language=language)


def filter_models(
    family: ModelFamily | None = None,
    *,
    role: str | None = None,
    available: bool | None = None,
) -> list[ModelRegistryEntry]:
    """Filter entries by family + role + availability.

    Convenience wrapper around ``MODEL_REGISTRY.filter(...)``.
    """
    return MODEL_REGISTRY.filter(family, role=role, available=available)


# ─── Legacy back-compat ────────────────────────────────────────────────────

# Re-export the legacy VISION_MODELS so existing imports continue
# to work. New code should use MODEL_REGISTRY.filter(family="ocr_vision").
__all__ = [
    "CLASSICAL_OCR",
    "FALLBACK_CHAIN_TEXT_LLM",
    "FALLBACK_CHAIN_VISION_LLM",
    "GOOGLE_AI_ULTRA_MODELS",
    "MODEL_REGISTRY",
    "TEXT_MODELS",
    "VISION_MODELS",
    "ModelFamily",
    "ModelProfile",
    "ModelRegistryEntry",
    "ModelRole",
    "filter_models",
    "model_for",
]
