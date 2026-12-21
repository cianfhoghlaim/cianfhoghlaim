"""Backwards-compatible shim for `agents.adk.operator.infra_orchestrator_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .operator.infra_orchestrator_agent import *  # noqa: F403
from .operator.infra_orchestrator_agent import __all__  # noqa: F401
