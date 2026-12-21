"""NCCA Leaving Certificate Gaeilge Specialist (`agents.tuatha.gael_agent`)."""
from __future__ import annotations

from .wiring import build_ncca_subject_agent

gael_agent, gael_agent_wire = build_ncca_subject_agent("gael")
gaeilge_agent = gael_agent

__all__ = ["gaeilge_agent", "gael_agent", "gael_agent_wire"]
