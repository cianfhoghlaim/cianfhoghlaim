"""ADK Web entrypoint (`root_agent`) for British Isles education policy research."""
from __future__ import annotations

from agents.adk.research.education_research_agent import (
    education_research_agent as root_agent,
)

__all__ = ["root_agent"]
