"""ADK Web entrypoint (`root_agent`) for the Leaving Certificate stage agent."""
from __future__ import annotations

from agents.adk.lc_subject_agent import lc_subject_agent as root_agent

__all__ = ["root_agent"]
