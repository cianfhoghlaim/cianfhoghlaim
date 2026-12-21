"""Backwards-compatible shim for `agents.adk.research.education_research_agent`."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .research.education_research_agent import *  # noqa: F403
from .research.education_research_agent import __all__  # noqa: F401
