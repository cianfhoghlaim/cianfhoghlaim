"""Backward-compatibility re-export shim for `agents.core.models`."""
from __future__ import annotations

from agents.core.models import (
    AgentContext,
    AgentRequest,
    AgentResponse,
    AgentTrace,
)

__all__ = [
    "AgentContext",
    "AgentRequest",
    "AgentResponse",
    "AgentTrace",
]
