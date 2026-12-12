"""ADK Web entrypoint (`root_agent`) for the Media-Intel scholarship agent."""
from __future__ import annotations

from agents.adk.comic_scholarship_agent import (
    comic_scholarship_agent as root_agent,
)

__all__ = ["root_agent"]
