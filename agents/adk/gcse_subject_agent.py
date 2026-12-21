"""Backwards-compatible shim for `agents.adk.stages.stage_agents` (`gcse_subject_agent`)."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .stages.stage_agents import GCSE_FUNCTIONS, GCSE_TOOLS, gcse_subject_agent

__all__ = ["GCSE_FUNCTIONS", "GCSE_TOOLS", "gcse_subject_agent"]
