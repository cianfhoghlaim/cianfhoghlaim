"""Backwards-compatible shim for `agents.adk.stages.stage_agents` (`jc_subject_agent`)."""
from __future__ import annotations

from agents.wiring import AGENT_REGISTRY  # noqa: F401

from .stages.stage_agents import JC_SUBJECT_FUNCTIONS, JC_SUBJECT_TOOLS, jc_subject_agent

__all__ = ["JC_SUBJECT_FUNCTIONS", "JC_SUBJECT_TOOLS", "jc_subject_agent"]
