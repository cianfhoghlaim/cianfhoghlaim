"""NCCA Leaving Certificate Computer Science Specialist (`agents.tuatha.comp_agent`)."""
from __future__ import annotations

from .wiring import build_ncca_subject_agent

comp_agent, comp_agent_wire = build_ncca_subject_agent("comp")
computer_science_agent = comp_agent

__all__ = ["comp_agent", "comp_agent_wire", "computer_science_agent"]
