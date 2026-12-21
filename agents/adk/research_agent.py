"""Backwards-compatible shim for `agents.adk.research.research_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .research.research_agent import *  # noqa: F403
from .research.research_agent import __all__  # noqa: F401
