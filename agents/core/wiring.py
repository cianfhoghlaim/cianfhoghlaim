"""Agent fleet wiring layer (`agents.core.wiring`).

Provides `AgentFramework`, `AgentFleetWiring`, `WireAgent`, and `wire_agent`
connecting every registered agent to the 5-backend `MemoryLayer`, the 5-layer
observability stack, and Pydantic v2 base models with graceful degradation.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

logger = logging.getLogger(__name__)


class AgentFramework(StrEnum):
    """The 5 frameworks supported by the Cianfhoghlaim agent fleet."""

    CUSTOM = "Custom"
    ADK = "ADK"
    ANTIGRAVITY = "Antigravity"
    PIPECAT = "Pipecat"
    COPILOTKIT = "CopilotKit"


@dataclass(frozen=True)
class AgentFleetWiring:
    """Per-agent wiring metadata for an agent in `AGENT_REGISTRY`."""

    agent_name: str
    module_slug: str
    module_path: str
    framework: AgentFramework
    display_name: str
    structured_prefix: str
    langfuse_trace_name: str
    cognee_dataset: str
    letta_agent_id: str
    litellm_routing_key: str
    web_integration: dict[str, Any] = field(default_factory=dict)
    domain: str = "cianfhoghlaim"
    description: str = ""

    @property
    def is_pipecat(self) -> bool:
        return self.framework == AgentFramework.PIPECAT

    @property
    def is_copilotkit(self) -> bool:
        return self.framework == AgentFramework.COPILOTKIT

    @property
    def is_custom(self) -> bool:
        return self.framework == AgentFramework.CUSTOM

    @property
    def is_adk(self) -> bool:
        return self.framework == AgentFramework.ADK

    @property
    def is_antigravity(self) -> bool:
        return self.framework == AgentFramework.ANTIGRAVITY


@dataclass
class WireAgent:
    """Per-agent runtime wire-up state."""

    agent: AgentFleetWiring
    observability_wired: bool = False
    memory_layer_wired: bool = False
    memory_layer_kind: str | None = None
    pydantic_models_wired: bool = False
    structured_prefix: str | None = None
    langfuse_wired: bool = False
    logfire_wired: bool = False
    mlflow_wired: bool = False
    ragas_scorer_wired: bool = False
    structlog_wired: bool = False


def _env_disable_wire() -> bool:
    return os.getenv("AGENT_FLEET_DISABLE_WIRE", "").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def wire_agent(wiring: Any) -> WireAgent:
    """Construct the wire-up state for an agent (hermetic-safe, never raises)."""
    structured_prefix = getattr(wiring, "structured_prefix", None)
    agent_name = getattr(wiring, "agent_name", getattr(wiring, "subject", "unknown"))

    if _env_disable_wire():
        return WireAgent(
            agent=wiring,
            structured_prefix=structured_prefix,
            observability_wired=False,
            memory_layer_wired=False,
            memory_layer_kind=None,
            pydantic_models_wired=False,
        )

    wire = WireAgent(agent=wiring, structured_prefix=structured_prefix)

    # 1. MemoryLayer Protocol
    try:
        from .memory import get_default_memory_layer

        wire.memory_layer_wired = True
        try:
            layer = get_default_memory_layer()
            wire.memory_layer_kind = layer.kind
        except Exception as exc:
            logger.debug("wire_agent(%s): memory_layer fallback: %s", agent_name, exc)
            wire.memory_layer_kind = "pending"
    except Exception as exc:
        logger.warning("wire_agent(%s): MemoryLayer probe failed: %s", agent_name, exc)
        wire.memory_layer_wired = False

    # 2. 5-layer observability hooks
    try:
        from .observability import attach_observability

        attach_observability(wire)
    except Exception as exc:
        logger.warning("wire_agent(%s): observability probe failed: %s", agent_name, exc)
        wire.observability_wired = False

    # 3. Pydantic v2 base models
    try:
        from .models import (  # noqa: F401
            AgentContext,
            AgentRequest,
            AgentResponse,
            AgentTrace,
        )

        wire.pydantic_models_wired = True
    except Exception as exc:
        logger.debug("wire_agent(%s): models import failed: %s", agent_name, exc)
        wire.pydantic_models_wired = False

    return wire


def get_wiring(agent_name: str) -> AgentFleetWiring:
    """Return the `AgentFleetWiring` for a registered `agent_name`."""
    from .registry import AGENT_REGISTRY

    try:
        return AGENT_REGISTRY[agent_name]
    except KeyError as exc:
        raise KeyError(
            f"No wiring for agent {agent_name!r}. Known: {sorted(AGENT_REGISTRY)}."
        ) from exc


def wiring_for_module_slug(module_slug: str) -> AgentFleetWiring | None:
    """Return the wiring for a module slug, or None if not found."""
    from .registry import AGENT_REGISTRY

    for wiring in AGENT_REGISTRY.values():
        if wiring.module_slug == module_slug:
            return wiring
    return None


__all__ = [
    "AgentFleetWiring",
    "AgentFramework",
    "WireAgent",
    "get_wiring",
    "wire_agent",
    "wiring_for_module_slug",
]
