"""Shared LiteLlm-wrapped LlmAgent constructor for Google ADK agents.

Routes every ADK agent through the canonical 3-tier model chain in MODEL_REGISTRY:
  1. Gemini API (AI Studio: ``gemini-4-neon-aistudio`` / ``gemini-4-carbon-aistudio`` / ``gemini-4-hydrogen-aistudio``)
  2. Vertex AI Gemini (``gemini-4-neon`` / ``gemini-4-carbon``)
  3. Local Unsloth Studio Gemma 4 (``gemma-4-26b-a4b`` / ``gemma-4-e4b``)
"""

from __future__ import annotations

import os
from typing import Any

from cianfhoghlaim.model_registry import MODEL_REGISTRY

try:
    from google.adk.agents import LlmAgent
    from google.adk.models.lite_llm import LiteLlm

    _HAS_ADK = True
except ImportError:
    _HAS_ADK = False
    LlmAgent = None  # type: ignore[assignment]
    LiteLlm = None  # type: ignore[assignment]

_LEGACY_ALIASES = {"minimax", "minimax-m3", "minimax/m2.5", "openai/o4-mini"}

_CANONICAL_ALIASES: dict[str, str] = {
    "carbon": "gemini-4-carbon-aistudio",
    "strong": "gemini-4-carbon-aistudio",
    "neon": "gemini-4-neon-aistudio",
    "default": "gemini-4-neon-aistudio",
    "multimodal": "gemini-4-neon-aistudio",
    "hydrogen": "gemini-4-hydrogen-aistudio",
    "fast": "gemini-4-hydrogen-aistudio",
    "lite": "gemini-4-hydrogen-aistudio",
}


def _litellm_api_base() -> str:
    try:
        from cianfhoghlaim.observability import env_config

        default_base = env_config.LITELLM_URL
    except Exception:
        default_base = "http://localhost:4000"
    raw = os.getenv("LITELLM_API_BASE", default_base).rstrip("/")
    return raw if raw.endswith("/v1") else f"{raw}/v1"


def _resolve_canonical_alias(model_alias: str | None) -> str:
    if not model_alias or model_alias in _LEGACY_ALIASES:
        try:
            return MODEL_REGISTRY.resolve("text_llm", "default")
        except Exception:
            return "gemini-4-neon-aistudio"
    normalized = model_alias.strip().lower()
    if normalized in _CANONICAL_ALIASES:
        return _CANONICAL_ALIASES[normalized]
    return model_alias


def make_litellm_agent(
    name: str,
    description: str,
    *,
    model_alias: str | None = None,
    temperature: float = 0.7,
    max_output_tokens: int = 8192,
    zone: str = "zone_a",
    local_only: bool = False,
    prefer_native_gemini: bool | None = None,
    use_interactions_api: bool | None = None,
    **kwargs: Any,
) -> Any:
    """Construct an LlmAgent routed via the canonical 3-tier Gemini -> Vertex -> Gemma 4 chain.

    Uses native `google.adk.models.google_llm.Gemini` when `ADK_USE_NATIVE_GEMINI=1`
    or `prefer_native_gemini=True` (in Zone-A with Gemini/Vertex credentials),
    otherwise falls back to `LiteLlm` (and strictly local `:8888` Gemma 4 in Zone-B).
    """
    if not _HAS_ADK:
        raise ImportError(
            "google-adk + litellm are required to construct an ADK agent. "
            "Install with `uv add 'google-adk[a2a]' litellm`."
        )

    from .google_ecosystem import resolve_adk_model

    resolved = _resolve_canonical_alias(model_alias)
    model = resolve_adk_model(
        resolved,
        zone=zone,
        local_only=local_only,
        prefer_native_gemini=prefer_native_gemini,
        use_interactions_api=use_interactions_api,
    )

    return LlmAgent(
        name=name,
        model=model,
        description=description,
        generate_content_config={
            "temperature": temperature,
            "max_output_tokens": max_output_tokens,
        },
        **kwargs,
    )


def litellm_model(
    model_alias: str | None = None,
    *,
    zone: str = "zone_a",
    local_only: bool = False,
    prefer_native_gemini: bool | None = None,
    use_interactions_api: bool | None = None,
) -> Any:
    """Return a Google ADK model wrapper around the canonical Cianfhoghlaim model chain."""
    if not _HAS_ADK:
        raise ImportError(
            "google-adk + litellm are required. Install with `uv add 'google-adk[a2a]' litellm`."
        )
    from .google_ecosystem import resolve_adk_model

    resolved = _resolve_canonical_alias(model_alias)
    return resolve_adk_model(
        resolved,
        zone=zone,
        local_only=local_only,
        prefer_native_gemini=prefer_native_gemini,
        use_interactions_api=use_interactions_api,
    )


__all__ = ["litellm_model", "make_litellm_agent"]
