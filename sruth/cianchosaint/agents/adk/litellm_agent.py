"""Shared LiteLlm-wrapped LlmAgent constructor for Cianchosaint Google ADK agents.

Routes every ADK agent through the canonical 3-tier model chain in MODEL_REGISTRY:
  1. Google AI Ultra / AI Studio (``gemini-3.5-flash-aistudio`` / ``gemini-4-carbon-aistudio``)
  2. Vertex AI Gemini (``gemini-3.5-flash``)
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

_LEGACY_ALIASES = {"", "default", "minimax", "minimax-m3", "minimax/m2.5", "openai/o4-mini"}


def _resolve_canonical_alias(model_alias: str | None) -> str:
    if not model_alias or model_alias in _LEGACY_ALIASES:
        return MODEL_REGISTRY.resolve("text_llm", "default")
    try:
        return MODEL_REGISTRY.resolve("text_llm", model_alias)
    except KeyError:
        return model_alias


def make_litellm_agent(
    name: str,
    description: str,
    *,
    model_alias: str | None = None,
    temperature: float = 0.7,
    max_output_tokens: int = 8192,
    **kwargs: Any,
) -> Any:
    """Construct an LlmAgent routed via the canonical 3-tier Gemini -> Vertex -> Gemma 4 chain."""
    if not _HAS_ADK:
        raise ImportError(
            "google-adk + litellm are required to construct an ADK agent. "
            "Install with `uv add google-adk litellm`."
        )

    resolved = _resolve_canonical_alias(model_alias)
    api_base = os.getenv(
        "LITELLM_API_BASE",
        os.getenv("LITELLM_BASE_URL", os.getenv("UNSLOTH_BASE_URL", "http://localhost:8888/v1")),
    )
    api_key = os.getenv("LITELLM_API_KEY", os.getenv("UNSLOTH_API_KEY", "unsloth"))

    model = LiteLlm(
        model=resolved,
        api_base=api_base,
        api_key=api_key,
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


def litellm_model(model_alias: str | None = None) -> Any:
    """Return a LiteLlm model wrapper around the canonical Cianfhoghlaim MODEL_REGISTRY chain."""
    if not _HAS_ADK:
        raise ImportError(
            "google-adk + litellm are required. Install with `uv add google-adk litellm`."
        )
    resolved = _resolve_canonical_alias(model_alias)
    api_base = os.getenv(
        "LITELLM_API_BASE",
        os.getenv("LITELLM_BASE_URL", os.getenv("UNSLOTH_BASE_URL", "http://localhost:8888/v1")),
    )
    api_key = os.getenv("LITELLM_API_KEY", os.getenv("UNSLOTH_API_KEY", "unsloth"))
    return LiteLlm(
        model=resolved,
        api_base=api_base,
        api_key=api_key,
    )


__all__ = ["litellm_model", "make_litellm_agent"]
