"""Backwards-compatible shim for `agents.adk.stages.stage_agents` (`lc_subject_agent`)."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .stages.stage_agents import LC_SUBJECT_FUNCTIONS, LC_SUBJECT_TOOLS, lc_subject_agent

__all__ = ["LC_SUBJECT_FUNCTIONS", "LC_SUBJECT_TOOLS", "lc_subject_agent"]
