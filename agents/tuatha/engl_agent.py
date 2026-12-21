"""NCCA Leaving Certificate English Specialist (`agents.tuatha.engl_agent`)."""
from __future__ import annotations

from .wiring import build_ncca_subject_agent

engl_agent, engl_agent_wire = build_ncca_subject_agent("engl")
english_agent = engl_agent

__all__ = ["engl_agent", "engl_agent_wire", "english_agent"]
