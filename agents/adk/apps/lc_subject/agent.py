"""ADK Web entrypoint (`root_agent`) for the Leaving Certificate stage agent."""
from __future__ import annotations

from agents.adk.stages.stage_agents import lc_subject_agent as root_agent

__all__ = ["root_agent"]
