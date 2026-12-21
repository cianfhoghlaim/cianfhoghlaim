"""NCCA Leaving Certificate Mathematics Specialist (`agents.tuatha.math_agent`)."""
from __future__ import annotations

from .wiring import build_ncca_subject_agent

math_agent, math_agent_wire = build_ncca_subject_agent("math")
mathematics_agent = math_agent

__all__ = ["math_agent", "math_agent_wire", "mathematics_agent"]
