"""ADK Web entrypoint (`root_agent`) for `infra_orchestrator_agent`."""
from __future__ import annotations

from agents.adk.operator.infra_orchestrator_agent import infra_orchestrator_agent as root_agent

__all__ = ["root_agent"]
