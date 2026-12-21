"""Backwards-compatible shim for `agents.adk.stages.stage_agents` (`alevel_subject_agent`)."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .stages.stage_agents import ALEVEL_FUNCTIONS, ALEVEL_TOOLS, alevel_subject_agent

__all__ = ["ALEVEL_FUNCTIONS", "ALEVEL_TOOLS", "alevel_subject_agent"]
