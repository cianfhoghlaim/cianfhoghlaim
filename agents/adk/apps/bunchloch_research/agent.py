"""ADK Web entrypoint (`root_agent`) for local bunchloch academic collection research."""
from __future__ import annotations

from agents.adk.research.bunchloch_research_agent import (
    bunchloch_research_agent as root_agent,
)

__all__ = ["root_agent"]
