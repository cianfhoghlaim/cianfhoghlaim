"""NCCA Leaving Certificate History Specialist (`agents.tuatha.hist_agent`)."""
from __future__ import annotations

from .wiring import build_ncca_subject_agent

hist_agent, hist_agent_wire = build_ncca_subject_agent("hist")
history_agent = hist_agent

__all__ = ["hist_agent", "hist_agent_wire", "history_agent"]
