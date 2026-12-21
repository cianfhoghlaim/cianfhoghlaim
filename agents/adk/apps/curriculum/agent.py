"""ADK Web entrypoint (`root_agent`) for the British Isles curriculum agent."""
from __future__ import annotations

from agents.adk.curriculum.curriculum_comparison_agent import (
    curriculum_comparison_agent as root_agent,
)

__all__ = ["root_agent"]
