"""ADK Web entrypoint (`root_agent`) for the AG-UI 1.0 streaming curriculum assistant."""
from __future__ import annotations

from agents.adk.curriculum.agui_curriculum_agent import (
    agui_curriculum_agent as root_agent,
)

__all__ = ["root_agent"]
