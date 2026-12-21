"""Backward-compatibility re-export shim for `agents.core.wiring`."""
from __future__ import annotations

from agents.core.registry import AGENT_REGISTRY
from agents.core.wiring import (
    AgentFleetWiring,
    AgentFramework,
    WireAgent,
    get_wiring,
    wire_agent,
    wiring_for_module_slug,
)

__all__ = [
    "AGENT_REGISTRY",
    "AgentFleetWiring",
    "AgentFramework",
    "WireAgent",
    "get_wiring",
    "wire_agent",
    "wiring_for_module_slug",
]
