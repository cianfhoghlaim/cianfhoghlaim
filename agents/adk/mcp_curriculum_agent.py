"""Backwards-compatible shim for `agents.adk.curriculum.mcp_curriculum_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .curriculum.mcp_curriculum_agent import *  # noqa: F403
from .curriculum.mcp_curriculum_agent import __all__  # noqa: F401
