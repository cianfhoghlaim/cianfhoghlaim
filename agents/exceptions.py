"""Backward-compatibility re-export shim for `agents.core.exceptions`."""
from __future__ import annotations

from agents.core.exceptions import (
    AgentConfigError,
    AgentDependencyMissingError,
    AgentError,
    AgentMemoryError,
    AgentObservabilityError,
    AgentRuntimeError,
    AgentTimeoutError,
    graceful_degradation,
    with_retry,
)

__all__ = [
    "AgentConfigError",
    "AgentDependencyMissingError",
    "AgentError",
    "AgentMemoryError",
    "AgentObservabilityError",
    "AgentRuntimeError",
    "AgentTimeoutError",
    "graceful_degradation",
    "with_retry",
]
