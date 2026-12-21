"""Pydantic AI Gateway Integration (`agents.services.gateway`).

Routes Pydantic AI agents through the canonical 3-tier `MODEL_REGISTRY` chain
(Google AI Ultra Gemini 4 -> Vertex AI Gemini -> Local Unsloth Studio Gemma 4).
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from typing import Any

from cianfhoghlaim.model_registry import MODEL_REGISTRY

logger = logging.getLogger(__name__)

try:
    from pydantic_ai import Agent

    HAS_PYDANTIC_AI = True
except ImportError:
    HAS_PYDANTIC_AI = False
    Agent = Any  # type: ignore[assignment,misc]

try:
    import logfire

    HAS_LOGFIRE = True
except ImportError:
    HAS_LOGFIRE = False

try:
    import litellm

    HAS_LITELLM = True
except ImportError:
    HAS_LITELLM = False


@dataclass
class GatewayConfig:
    """Configuration for Pydantic AI Gateway routing."""

    gateway_url: str = field(
        default_factory=lambda: os.getenv(
            "PYDANTIC_AI_GATEWAY_URL",
            "https://gateway.pydantic.dev/proxy",
        )
    )
    api_key: str | None = field(
        default_factory=lambda: os.getenv("PYDANTIC_AI_GATEWAY_API_KEY")
    )
    max_cost_per_request: str = "$1.00"
    max_cost_per_session: str = "$10.00"
    default_model: str = field(
        default_factory=lambda: f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'default')}"
    )
    strong_model: str = field(
        default_factory=lambda: f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'strong')}"
    )
    fallback_model: str = field(
        default_factory=lambda: f"local/unsloth:{MODEL_REGISTRY.resolve('text_llm', 'fallback')}"
    )
    light_fallback_model: str = field(
        default_factory=lambda: f"local/unsloth:{MODEL_REGISTRY.resolve('text_llm', 'fallback_light')}"
    )
    irish_model: str = field(
        default_factory=lambda: f"local/unsloth:{MODEL_REGISTRY.resolve('text_llm', 'fallback')}"
    )
    max_tokens: int = 8192
    temperature: float = 0.7
    timeout: int = 60
    max_retries: int = 3
    retry_delay: float = 1.0


gateway_config = GatewayConfig()


def setup_observability() -> None:
    """Instrument LiteLLM with Logfire and Langfuse callbacks when configured."""
    if HAS_LOGFIRE and HAS_LITELLM:
        logfire.instrument_litellm()
    if HAS_LITELLM and os.getenv("LANGFUSE_HOST"):
        litellm.success_callback = ["langfuse"]
        litellm.failure_callback = ["langfuse"]


MODEL_CAPABILITIES: dict[str, dict[str, Any]] = {
    f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'strong')}": {
        "strengths": ["complex_reasoning", "code", "long_context", "analysis"],
        "cost_tier": "high",
        "max_tokens": 32768,
    },
    f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'multimodal')}": {
        "strengths": ["multimodal", "vision", "grounding", "balanced"],
        "cost_tier": "medium",
        "max_tokens": 32768,
    },
    f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'default')}": {
        "strengths": ["speed", "grounding", "curriculum", "balanced"],
        "cost_tier": "low",
        "max_tokens": 16384,
    },
    f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'fast')}": {
        "strengths": ["speed", "cost_effective", "extraction"],
        "cost_tier": "low",
        "max_tokens": 8192,
    },
    f"local/unsloth:{MODEL_REGISTRY.resolve('text_llm', 'fallback')}": {
        "strengths": ["multilingual", "irish", "celtic", "local_airgapped"],
        "cost_tier": "local",
        "max_tokens": 16384,
    },
    f"local/unsloth:{MODEL_REGISTRY.resolve('text_llm', 'fallback_light')}": {
        "strengths": ["speed", "irish", "edge", "local_airgapped"],
        "cost_tier": "local",
        "max_tokens": 8192,
    },
}


def select_model_for_task(
    task_type: str,
    language: str = "en",
    cost_priority: str = "balanced",
) -> str:
    """Select optimal model for a task from the canonical Gemini 4 -> Gemma 4 chain."""
    if cost_priority == "local":
        if task_type in ("extraction", "classification", "summarization"):
            return f"local/unsloth:{MODEL_REGISTRY.resolve('text_llm', 'fallback_light')}"
        return f"local/unsloth:{MODEL_REGISTRY.resolve('text_llm', 'fallback')}"

    if language in ("ga", "gd", "cy") or task_type == "translation":
        if cost_priority == "high":
            return f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'strong')}"
        return f"local/unsloth:{MODEL_REGISTRY.resolve('text_llm', 'fallback')}"

    if task_type in ("curriculum_analysis", "exam_validation", "research"):
        return f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'strong')}"

    if task_type in ("extraction", "classification", "summarization"):
        return f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'fast')}"

    return gateway_config.default_model


def create_curriculum_agent(
    model: str | None = None,
    max_cost: str | None = None,
) -> Any:
    """Create a Pydantic AI agent for curriculum analysis tasks."""
    if not HAS_PYDANTIC_AI:
        raise ImportError("pydantic_ai is required for create_curriculum_agent")
    chosen = model or select_model_for_task("curriculum_analysis")
    cost_limit = max_cost or gateway_config.max_cost_per_request
    return Agent(
        chosen,
        model_settings={
            "max_tokens": gateway_config.max_tokens,
            "temperature": gateway_config.temperature,
            "timeout": gateway_config.timeout,
            "experimental_max_cost_limit": cost_limit,
        },
        system_prompt=(
            "You are an expert in British Isles & Celtic education curricula. "
            "Cite NCCA, CfE, CfW, CCEA, and DfE outcomes accurately and preserve bilingual terminology."
        ),
    )


def create_translation_agent(
    source_lang: str = "en",
    target_lang: str = "ga",
    max_cost: str | None = None,
) -> Any:
    """Create a Pydantic AI agent for Celtic language translation."""
    if not HAS_PYDANTIC_AI:
        raise ImportError("pydantic_ai is required for create_translation_agent")
    chosen = select_model_for_task("translation", language=target_lang)
    cost_limit = max_cost or gateway_config.max_cost_per_request
    return Agent(
        chosen,
        model_settings={
            "max_tokens": gateway_config.max_tokens,
            "temperature": 0.3,
            "timeout": gateway_config.timeout,
            "experimental_max_cost_limit": cost_limit,
        },
        system_prompt=(
            f"Translate educational content accurately from {source_lang} to {target_lang}, "
            "preserving An Caighdeán Oifigiúil and official Téarma.ie terminology."
        ),
    )


def create_extraction_agent(
    schema_type: str = "curriculum",
    max_cost: str | None = None,
) -> Any:
    """Create a Pydantic AI agent for structured curriculum/exam extraction."""
    if not HAS_PYDANTIC_AI:
        raise ImportError("pydantic_ai is required for create_extraction_agent")
    chosen = select_model_for_task("extraction")
    cost_limit = max_cost or gateway_config.max_cost_per_request
    return Agent(
        chosen,
        model_settings={
            "max_tokens": gateway_config.max_tokens,
            "temperature": 0.1,
            "timeout": gateway_config.timeout,
            "experimental_max_cost_limit": cost_limit,
        },
        system_prompt=f"Extract structured {schema_type} entities with verbatim source provenance.",
    )


def create_research_agent(
    topic: str = "education",
    max_cost: str | None = None,
) -> Any:
    """Create a Pydantic AI agent for educational research tasks."""
    if not HAS_PYDANTIC_AI:
        raise ImportError("pydantic_ai is required for create_research_agent")
    chosen = select_model_for_task("research", cost_priority="high")
    cost_limit = max_cost or "$2.00"
    return Agent(
        chosen,
        model_settings={
            "max_tokens": 16384,
            "temperature": 0.8,
            "timeout": 120,
            "experimental_max_cost_limit": cost_limit,
        },
        system_prompt=f"Educational research specialist in {topic} across the British Isles.",
    )


def get_model_cost_tier(model: str) -> str:
    return str(MODEL_CAPABILITIES.get(model, {}).get("cost_tier", "unknown"))


def estimate_request_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    pricing = {
        f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'strong')}": {"input": 1.25, "output": 5.0},
        f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'multimodal')}": {"input": 0.30, "output": 1.20},
        f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'default')}": {"input": 0.15, "output": 0.60},
        f"gateway/google:{MODEL_REGISTRY.resolve('text_llm', 'fast')}": {"input": 0.075, "output": 0.30},
        f"local/unsloth:{MODEL_REGISTRY.resolve('text_llm', 'fallback')}": {"input": 0.0, "output": 0.0},
        f"local/unsloth:{MODEL_REGISTRY.resolve('text_llm', 'fallback_light')}": {"input": 0.0, "output": 0.0},
    }
    p = pricing.get(model, {"input": 1.0, "output": 5.0})
    return (input_tokens / 1_000_000) * p["input"] + (output_tokens / 1_000_000) * p["output"]


def initialize_gateway() -> None:
    setup_observability()


__all__ = [
    "HAS_LITELLM",
    "HAS_LOGFIRE",
    "HAS_PYDANTIC_AI",
    "MODEL_CAPABILITIES",
    "GatewayConfig",
    "create_curriculum_agent",
    "create_extraction_agent",
    "create_research_agent",
    "create_translation_agent",
    "estimate_request_cost",
    "gateway_config",
    "get_model_cost_tier",
    "initialize_gateway",
    "select_model_for_task",
    "setup_observability",
]
