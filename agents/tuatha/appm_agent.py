"""NCCA Leaving Certificate Applied Mathematics Specialist (`agents.tuatha.appm_agent`)."""
from __future__ import annotations

from .wiring import build_ncca_subject_agent

appm_agent, appm_agent_wire = build_ncca_subject_agent("appm")
applied_mathematics_agent = appm_agent

__all__ = ["applied_mathematics_agent", "appm_agent", "appm_agent_wire"]
