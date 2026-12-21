"""Backwards-compatible shim for `agents.adk.orchestrators.root_agent` (`cian_root_agent`)."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .orchestrators.root_agent import (
    build_cian_root_adk_agent,
    cian_root_agent,
)
from .orchestrators.root_agent import (
    cian_root_agent as root_agent,
)

__all__ = ["build_cian_root_adk_agent", "cian_root_agent", "root_agent"]
