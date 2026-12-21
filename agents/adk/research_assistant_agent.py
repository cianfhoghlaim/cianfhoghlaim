"""Backwards-compatible shim for `agents.adk.research.research_agent` (`research_assistant_agent`)."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .research.research_agent import (
    compare_languages,
    curriculum_research,
    language_comparison,
    mythology_research,
    research_assistant_agent,
    research_curriculum,
    research_mythology,
)

__all__ = [
    "compare_languages",
    "curriculum_research",
    "language_comparison",
    "mythology_research",
    "research_assistant_agent",
    "research_curriculum",
    "research_mythology",
]
