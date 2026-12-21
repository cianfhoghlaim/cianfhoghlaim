"""Backwards-compatible shim for `agents.adk.orchestrators.enhanced_orchestrator`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .orchestrators.enhanced_orchestrator import *  # noqa: F403
from .orchestrators.enhanced_orchestrator import __all__  # noqa: F401
