"""NCCA Leaving Certificate Chemistry Specialist (`agents.tuatha.chem_agent`)."""
from __future__ import annotations

from .wiring import build_ncca_subject_agent

chem_agent, chem_agent_wire = build_ncca_subject_agent("chem")
chemistry_agent = chem_agent

__all__ = ["chem_agent", "chem_agent_wire", "chemistry_agent"]
